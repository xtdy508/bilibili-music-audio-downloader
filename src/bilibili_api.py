"""B 站 API 封装：获取收藏夹视频列表、解析视频链接等。"""

import os
import re
import sys
import time
from typing import List

import requests

# ── 路径修复 ──
_project_root = __file__
for _ in range(2):
    _project_root = os.path.dirname(_project_root)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from src.config import BILIBILI_COOKIE, USER_AGENT, REQUEST_TIMEOUT


def normalize_fav_url(url: str) -> str:
    """将收藏夹链接统一转换为 list/mlXXXXXX 格式。"""
    fid_match = re.search(r"fid=(\d+)", url)
    if fid_match:
        return f"https://www.bilibili.com/list/ml{fid_match.group(1)}"
    if "list/ml" in url:
        return url
    raise ValueError(f"无法识别的收藏夹链接: {url}")


def extract_fid(url: str) -> str:
    """从 URL 中提取收藏夹 media_id（fid）。"""
    m = re.search(r"ml(\d+)", url)
    if m:
        return m.group(1)
    m = re.search(r"fid=(\d+)", url)
    if m:
        return m.group(1)
    raise ValueError(f"无法从 URL 中解析 fid: {url}")


def _bilibili_headers(referer: str = "") -> dict:
    return {
        "User-Agent": USER_AGENT,
        "Referer": referer or "https://www.bilibili.com/",
        "Cookie": BILIBILI_COOKIE,
    }


def fetch_fav_video_urls(fav_url: str) -> List[str]:
    """通过 B 站收藏夹 JSON API 分页获取所有视频 URL。"""
    fid = extract_fid(fav_url)
    headers = _bilibili_headers(fav_url)

    video_urls: List[str] = []
    pn = 1
    page_size = 30

    while True:
        api = (
            f"https://api.bilibili.com/x/v3/fav/resource/list"
            f"?media_id={fid}&pn={pn}&ps={page_size}"
        )
        resp = requests.get(api, headers=headers, timeout=REQUEST_TIMEOUT)
        if resp.status_code != 200:
            raise ConnectionError(
                f"请求收藏夹 API 失败: status {resp.status_code}"
            )
        data = resp.json()
        if data.get("code") != 0:
            raise ValueError(
                f"收藏夹 API 返回错误: {data.get('message')}"
            )

        medias = data.get("data", {}).get("medias") or []
        if not medias:
            break

        for item in medias:
            url = _resolve_item_url(item, headers)
            if url:
                video_urls.append(url)

        total = (
            data.get("data", {}).get("info", {}).get("media_count") or 0
        )
        if len(video_urls) >= total:
            break
        pn += 1
        time.sleep(0.3)

    return video_urls


def _resolve_item_url(item: dict, headers: dict) -> str | None:
    """解析单个收藏项，返回视频页面 URL 或 None。"""
    try:
        # 1) 直接 bvid
        bvid = (
            item.get("bvid")
            or item.get("bvid_str")
            or item.get("bv")
            or item.get("bv_id")
        )
        if bvid and str(bvid).upper().startswith("BV"):
            return f"https://www.bilibili.com/video/{bvid}"

        # 2) aid 数字 → view API 获取 bvid
        aid = None
        for k in ("aid", "id", "av_id"):
            v = item.get(k)
            if v and str(v).isdigit():
                aid = int(v)
                break
        if aid:
            try:
                view_api = (
                    f"https://api.bilibili.com/x/web-interface/view?aid={aid}"
                )
                vresp = requests.get(
                    view_api, headers=headers, timeout=10
                )
                if vresp.status_code == 200:
                    vdata = vresp.json()
                    if vdata.get("code") == 0:
                        bvid = vdata.get("data", {}).get("bvid")
                        if bvid:
                            return (
                                f"https://www.bilibili.com/video/{bvid}"
                            )
            except Exception:
                pass

        # 3) 短链 / 跳转链接
        short_link = (
            item.get("short_link")
            or item.get("link")
            or item.get("short_url")
        )
        if short_link:
            if short_link.startswith("/"):
                return "https://www.bilibili.com" + short_link
            if short_link.startswith("http"):
                r = requests.head(
                    short_link,
                    headers=headers,
                    allow_redirects=True,
                    timeout=10,
                )
                return r.url or short_link
            return short_link

        # 4) 兜底：尝试嵌套字段
        for key in ("link", "url", "shortUrl", "short_link_url"):
            val = item.get(key)
            if val:
                return val
    except Exception:
        pass
    return None
