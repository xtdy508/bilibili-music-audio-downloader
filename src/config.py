"""配置管理模块：从 .env 文件加载敏感配置和收藏夹预设。"""

import os
import tempfile
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env 文件（项目根目录）
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_path)


# ── Cookie 配置 ──────────────────────────────────────────────
BILIBILI_COOKIE: str = os.getenv("BILIBILI_COOKIE", "")
USE_COOKIE: bool = os.getenv("USE_COOKIE", "true").lower() == "true"


# ── 预设收藏夹 ───────────────────────────────────────────────
# 格式: {编号: (名称, URL)}
# URL 可同时包含完整带 fid 的空间链接
FAVORITES: dict[str, tuple[str, str]] = {
    "1": (
        "二次元歌单",
        "https://space.bilibili.com/515326200/favlist?fid=2522571800&ftype=create&spm_id_from=333.1007.0.0",
    ),
    "2": (
        "精二",
        "https://space.bilibili.com/515326200/favlist?fid=3675056800&ftype=create&spm_id_from=333.1007.0.0",
    ),
}


# ── 路径与通用常量 ────────────────────────────────────────────
START_INDEX: int = 985          # 起始编号（最早收藏）
DIGITS: int = 3                 # 编号位数补零

USER_AGENT: str = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/91.0.4472.124 Safari/537.36"
)
REQUEST_TIMEOUT: int = 20


def get_cookie_file() -> str | None:
    """创建 Netscape 格式的临时 Cookie 文件供 yt-dlp 使用。

    返回临时文件路径，如果 Cookie 为空或禁用则返回 None。
    """
    if not USE_COOKIE or not BILIBILI_COOKIE:
        return None

    cookies: dict[str, str] = {}
    for item in BILIBILI_COOKIE.split("; "):
        if "=" in item:
            key, value = item.split("=", 1)
            cookies[key] = value

    if not cookies:
        return None

    tmp = tempfile.NamedTemporaryFile(
        mode="w", delete=False, suffix=".txt", encoding="utf-8"
    )
    tmp.write("# Netscape HTTP Cookie File\n")
    tmp.write("# This is a generated file! Do not edit.\n\n")
    for name, value in cookies.items():
        tmp.write(f".bilibili.com\tTRUE\t/\tFALSE\t0\t{name}\t{value}\n")
    tmp.close()
    return tmp.name
