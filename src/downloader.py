"""B 站收藏夹音频下载器 — CLI 入口。

用法:
    python -m src.downloader
    python -m src.downloader --simulate
    python -m src.downloader --no-cookie --url <收藏夹链接> --count 50
"""

import os
import sys
import time
import argparse
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# ── 路径修复：确保直接运行 `python src/downloader.py` 也能找到 src 包 ──
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

import yt_dlp
from tqdm import tqdm

from src.config import (
    FAVORITES,
    START_INDEX,
    DIGITS,
    get_cookie_file,
)
from src.bilibili_api import normalize_fav_url, fetch_fav_video_urls
from src.converter import convert_m4a_to_mp3
from src.utils import append_to_archive, save_failed_items


# ── 交互菜单 ──────────────────────────────────────────────────


def select_favorite() -> tuple[str, int | None]:
    """交互式菜单选择收藏夹和下载数量。

    Returns:
        (fav_url, download_count) — download_count 为 None 表示全部。
    """
    print("\n" + "=" * 60)
    print("[音乐] 欢迎使用 B 站音频下载器！")
    print("下载格式说明：")
    print("  输入 '1.50'  -> 下载二次元歌单的前50个")
    print("  输入 '3.22'  -> 下载自定义收藏夹的前22项")
    print("  输入 '2.all' -> 下载精二收藏夹的全部内容")
    print("=" * 60)
    print("收藏夹选项：")
    for key in ("1", "2"):
        name, url = FAVORITES[key]
        print(f"  {key}. {name}")
    print("  3. 自定义输入其他收藏夹链接")
    print("=" * 60)

    while True:
        raw = input("请输入下载选择（格式: 编号.数量）: ").strip()

        choice: str
        count: int | None = None
        if "." in raw:
            try:
                choice_part, count_part = raw.split(".", 1)
                choice = choice_part.strip()
                if count_part.lower() == "all":
                    count = None
                else:
                    count = int(count_part)
            except ValueError:
                print("[错误] 格式错误，请使用 '编号.数量'（如 1.50 或 2.all）")
                continue
        else:
            choice = raw.strip()
            count = None

        if choice in FAVORITES:
            name, url = FAVORITES[choice]
            print(f"将下载 {name} 的前{count if count else '全部'}个视频")
            return url, count
        elif choice == "3":
            custom = input("请输入收藏夹链接: ").strip()
            if custom:
                print(f"将下载自定义收藏夹的前{count if count else '全部'}个视频")
                return custom, count
            print("[错误] 链接不能为空。")
        else:
            print("[错误] 无效选择（请输入 1、2 或 3）")


# ── 下载核心 ──────────────────────────────────────────────────


def download_with_retry(
    url: str,
    ydl_opts: dict,
    max_retries: int = 3,
) -> bool:
    """单个 URL 下载，失败时重试。"""
    for attempt in range(1, max_retries + 1):
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            return True
        except Exception as e:
            print(f"  下载失败 (尝试 {attempt}/{max_retries}): {e}")
            if attempt >= max_retries:
                break
            time.sleep(5)
    return False


def _build_outtmpl(output_dir: str, index: int) -> str:
    """构造 yt-dlp 输出模板：`{编号} {标题}.{ext}`"""
    seq = START_INDEX + 1 - index  # 递减编号
    seq_str = str(seq).zfill(DIGITS)
    return os.path.join(output_dir, f"{seq_str} %(title)s.%(ext)s")


def run_download(
    fav_url: str,
    output_root: str | None = None,
    simulate: bool = False,
    workers: int = 8,
    download_count: int | None = None,
) -> None:
    """下载主流程。"""
    fav_url = normalize_fav_url(fav_url)

    # ── 输出目录 ──
    if output_root is None:
        if getattr(sys, "frozen", False):
            script_dir = os.path.dirname(sys.executable)
        else:
            # 项目根目录 = src/ 的父目录
            script_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        output_root = os.path.join(script_dir, "output", "bili_downloads")

    today = datetime.now().strftime("%Y-%m-%d")
    run_number = 1
    while True:
        output_dir = os.path.join(output_root, f"{today}-{run_number}")
        if not os.path.exists(output_dir):
            break
        run_number += 1
    os.makedirs(output_dir, exist_ok=True)
    print(f"[文件夹] 今天的第 {run_number} 次下载 -> {output_dir}")

    download_archive = os.path.join(output_dir, "downloaded.txt")

    # ── Cookie ──
    cookie_path = get_cookie_file()
    if cookie_path:
        print("[钥匙] 使用 Cookie 认证下载")
    else:
        print("[信息] 未使用 Cookie（可能无法下载高清/会员内容）")

    # ── 获取视频列表 ──
    try:
        video_urls = fetch_fav_video_urls(fav_url)
        video_urls.reverse()  # 最老的编号最大，最新的编号最小
    except Exception as e:
        print(f"[错误] 获取收藏夹列表失败: {e}")
        return

    total = len(video_urls)
    print(f"[信息] 共找到 {total} 个视频条目")
    print(f"编号范围: {START_INDEX} ~ {START_INDEX - total + 1}")

    # ── 下载顺序：最新优先，再截取数量 ──
    download_order = video_urls[::-1]
    if download_count is not None:
        if download_count <= 0:
            print("[警告] 下载数量无效，将下载全部内容。")
        elif download_count < total:
            download_order = download_order[:download_count]
            print(f"[目标] 将下载最新的 {download_count} 个视频")
        else:
            print(f"请求 {download_count} 个，收藏夹只有 {total} 个，下载全部。")

    failed_items: list[tuple[int, str]] = []

    if simulate:
        print("\n[模拟] 模拟模式 - 仅打印不会下载:\n")
        for idx, vurl in enumerate(download_order, start=1):
            orig_idx = len(video_urls) - idx
            seq = START_INDEX - orig_idx + 1
            print(f"  [{str(seq).zfill(DIGITS)}] {vurl}")
        _cleanup_cookie(cookie_path)
        return

    # ── 并行下载 ──
    print(f"\n[下载] 启动 {workers} 线程并行下载...\n")

    def worker_task(index: int, video_url: str):
        outtmpl = _build_outtmpl(output_dir, index)
        opts = {
            "format": "bestaudio/best",
            "outtmpl": outtmpl,
            "download_archive": download_archive,
            "ignoreerrors": False,
            "noplaylist": True,
            "quiet": False,
            "no_warnings": False,
            "compat_opts": ["no-colors"],
            "restrictfilenames": False,
            "cookiefile": cookie_path,
            "http_headers": {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/91.0.4472.124 Safari/537.36"
                ),
                "Referer": "https://www.bilibili.com/",
            },
        }
        ok = download_with_retry(video_url, opts, max_retries=3)
        if ok:
            try:
                append_to_archive(download_archive, video_url)
            except Exception:
                pass
        return (index, video_url, ok)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {}
        for idx, vurl in enumerate(download_order, start=1):
            orig_idx = len(video_urls) - idx
            futures[pool.submit(worker_task, orig_idx, vurl)] = (orig_idx, vurl)

        with tqdm(total=len(futures), desc="下载进度", unit="个") as pbar:
            for future in as_completed(futures):
                try:
                    seq, vurl, ok = future.result()
                    if not ok:
                        failed_items.append((seq, vurl))
                except Exception as e:
                    orig_idx = futures[future][0]
                    seq = 985 - orig_idx + 1
                    failed_items.append((seq, futures[future][1]))
                    print(f"  [警告] 任务异常: {e}")
                finally:
                    pbar.update(1)

    _cleanup_cookie(cookie_path)

    # ── 结果 ──
    if failed_items:
        print(f"\n[警告] 下载完成，{len(failed_items)} 项失败")
        save_failed_items(failed_items, output_dir)
    else:
        print("\n[完成] 所有任务下载成功！")

    # ── 询问转换 ──
    _prompt_conversion(output_dir, simulate)


def _cleanup_cookie(path: str | None) -> None:
    """清理临时 Cookie 文件。"""
    if path:
        try:
            os.unlink(path)
        except Exception:
            pass


def _prompt_conversion(output_dir: str, simulate: bool) -> None:
    """10 秒倒计时询问是否转 mp3，超时自动转换。"""
    if simulate:
        return

    print("\n" + "=" * 50)
    print("是否将刚下载的 m4a 文件转换为 mp3 格式？")
    print("【10 秒内输入 2 可取消，否则自动开始转换】")

    user_input: list[str | None] = [None]
    done = threading.Event()

    def _reader():
        try:
            user_input[0] = input(
                "输入 2 取消，直接回车或等待 10 秒自动转换: "
            ).strip()
        except (EOFError, KeyboardInterrupt):
            pass
        finally:
            done.set()

    t = threading.Thread(target=_reader, daemon=True)
    t.start()

    for remaining in range(10, 0, -1):
        if done.is_set():
            break
        print(
            f"\r[等待] 倒计时 {remaining} 秒...（输入 2 取消）",
            end="",
            flush=True,
        )
        time.sleep(1)
    print()

    choice = user_input[0] if user_input[0] is not None else ""
    if choice == "2":
        print("已取消格式转换。")
    else:
        print("开始 m4a -> mp3 转换（8 线程并行）...")
        convert_m4a_to_mp3(output_dir, max_workers=8)


# ── 入口 ──────────────────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(
        description="下载 B 站收藏夹音频到本地。"
    )
    parser.add_argument(
        "--simulate",
        action="store_true",
        help="模拟模式：只打印不下载。",
    )
    parser.add_argument(
        "--output-root",
        default=None,
        help="输出根目录，默认 ./output/bili_downloads/。",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=8,
        help="并行下载线程数，默认 8。",
    )
    parser.add_argument(
        "--no-cookie",
        action="store_true",
        help="不使用 Cookie 下载。",
    )
    parser.add_argument(
        "--url",
        default=None,
        help="直接指定收藏夹 URL，跳过菜单（可选）。",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=None,
        help="下载数量，配合 --url 使用。",
    )

    args = parser.parse_args()

    if args.no_cookie:
        import src.config as cfg
        cfg.USE_COOKIE = False

    # 获取收藏夹 URL
    if args.url:
        fav_url = args.url
        download_count = args.count
    else:
        fav_url, download_count = select_favorite()

    print(f"\n开始处理: {fav_url}")
    try:
        run_download(
            fav_url,
            output_root=args.output_root,
            simulate=args.simulate,
            workers=args.workers,
            download_count=download_count,
        )
        print("处理完成。")
    except Exception as e:
        print(f"处理失败: {e}")
        raise


if __name__ == "__main__":
    main()
