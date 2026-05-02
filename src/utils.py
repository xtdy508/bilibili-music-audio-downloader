"""通用工具模块：线程安全的归档写入、失败记录保存等。"""

import os
import threading
from datetime import datetime
from typing import List, Tuple

_archive_lock = threading.Lock()


def append_to_archive(archive_path: str, url: str) -> None:
    """线程安全地将已下载 URL 追加到归档文件。"""
    with _archive_lock:
        with open(archive_path, "a", encoding="utf-8") as f:
            f.write(url + "\n")


def save_failed_items(
    failed_list: List[Tuple[int, str]], output_dir: str
) -> None:
    """将下载失败的项目保存到 TXT 文件。"""
    if not failed_list:
        return

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    failed_file = os.path.join(output_dir, f"下载失败_{timestamp}.txt")

    with open(failed_file, "w", encoding="utf-8") as f:
        f.write(
            f"下载失败记录 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        )
        f.write(f"共 {len(failed_list)} 项失败\n")
        f.write("=" * 60 + "\n\n")
        for idx, vurl in failed_list:
            f.write(f"序号: {idx}\n")
            f.write(f"URL: {vurl}\n")
            # 尝试从 URL 中提取视频标识
            vid = _extract_video_id(vurl)
            if vid:
                f.write(f"视频ID: {vid}\n")
            f.write("-" * 60 + "\n")

    print(f"\n下载失败记录已保存到: {failed_file}")


def _extract_video_id(url: str) -> str | None:
    """从 URL 中提取 BV/av 号。"""
    try:
        if "bvid=" in url:
            return url.split("bvid=")[1].split("&")[0]
        if "video/" in url:
            return url.split("video/")[1].split("?")[0]
        if "avid=" in url:
            return "av" + url.split("avid=")[1].split("&")[0]
    except Exception:
        pass
    return None
