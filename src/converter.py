"""音频格式转换模块：m4a → mp3，支持并行转换。"""

import os
import shutil
import subprocess
import concurrent.futures
from typing import List, Tuple

from tqdm import tqdm


def check_ffmpeg() -> bool:
    """检查系统是否安装了 ffmpeg。"""
    return shutil.which("ffmpeg") is not None


def _convert_single(args: Tuple[str, str]) -> str:
    """转换单个 m4a 文件为 mp3，成功后删除原始文件。"""
    m4a_path, mp3_path = args
    try:
        cmd = [
            "ffmpeg",
            "-i", m4a_path,
            "-codec:a", "libmp3lame",
            "-qscale:a", "2",
            mp3_path,
            "-y",
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        os.remove(m4a_path)
        return (
            f"成功转换: {os.path.basename(m4a_path)}"
            f" -> {os.path.basename(mp3_path)}"
        )
    except subprocess.CalledProcessError as e:
        return f"转换失败 {os.path.basename(m4a_path)}: {e.stderr.decode(errors='replace')}"
    except Exception as e:
        return f"转换失败 {os.path.basename(m4a_path)}: {e}"


def convert_m4a_to_mp3(
    output_dir: str,
    max_workers: int = 8,
) -> None:
    """将输出目录下所有 m4a 文件并行转换为 mp3。"""
    if not check_ffmpeg():
        print("[错误] 未找到 ffmpeg，请安装后重试。（https://ffmpeg.org/download.html）")
        return

    m4a_files: List[Tuple[str, str]] = []
    for fname in os.listdir(output_dir):
        if fname.lower().endswith(".m4a"):
            m4a_path = os.path.join(output_dir, fname)
            mp3_path = os.path.join(output_dir, fname[:-4] + ".mp3")
            m4a_files.append((m4a_path, mp3_path))

    if not m4a_files:
        print("没有找到需要转换的 m4a 文件。")
        return

    print(f"找到 {len(m4a_files)} 个 m4a 文件需要转换（{max_workers} 线程并行）。")

    results: List[str] = []
    with concurrent.futures.ThreadPoolExecutor(
        max_workers=max_workers
    ) as executor:
        results = list(
            tqdm(
                executor.map(_convert_single, m4a_files),
                total=len(m4a_files),
                desc="转换进度",
                unit="个",
            )
        )

    success = sum(1 for r in results if r.startswith("成功转换"))
    for r in results:
        mark = "[OK]" if r.startswith("成功转换") else "[失败]"
        print(f"  {mark} {r}")

    print(f"转换完成: {success}/{len(m4a_files)} 个文件成功转换。")
