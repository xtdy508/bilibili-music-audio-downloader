# Bilibili 收藏夹音频下载器

从 B 站收藏夹批量下载音频（音乐）的 Python 工具。

## 功能特性

- 支持多个预设收藏夹（二次元歌单、精二）
- 支持自定义收藏夹链接
- 支持指定下载数量（最新收藏优先）
- 多线程并行下载
- 自动转换为 MP3 格式
- 批量重命名编号（985 开始递减）
- Cookie 认证支持

## 环境要求

- Python 3.9+
- FFmpeg（用于音频格式转换）

## 安装

```bash
# 1. 克隆仓库
git clone https://github.com/xtdy508/bilibili-music-audio-downloader.git
cd bilibili-audio-downloader

# 2. 创建虚拟环境（推荐）
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

# 3. 安装依赖
pip install -r requirements.txt
```

## 配置 Cookie

1. 打开 [bilibili.com](https://www.bilibili.com) 并登录
2. 按 F12 打开开发者工具 → Network → 任意请求 → Request Headers → Cookie
3. 复制完整 Cookie 字符串
4. 编辑项目根目录下的 `.env` 文件，替换 `BILIBILI_COOKIE` 的值

> ⚠️ **安全提示**：Cookie 已从代码中移除，存储在 `.env` 文件中。
> `.env` 已被 `.gitignore` 忽略，不会提交到 Git 仓库。

## 使用方法

```bash
# 激活虚拟环境
.venv\Scripts\activate

# 交互模式运行
python -m src.downloader

# 模拟模式（只打印不下载）
python -m src.downloader --simulate

# 直接指定收藏夹 URL（跳过菜单）
python -m src.downloader --url "https://space.bilibili.com/515326200/favlist?fid=2522571800" --count 20

# 不使用 Cookie
python -m src.downloader --no-cookie

# 指定并发线程数
python -m src.downloader --workers 16
```

### 下载选项

- `1.50` - 下载二次元歌单前 50 个
- `2.all` - 下载精二收藏夹全部
- `3.22` - 自定义收藏夹前 22 个
- `1` - 下载二次元歌单全部

## 输出目录

```
output/
└── bili_downloads/
    └── 2024-01-15-1/      # 日期-第几次运行
        ├── 600_xxxx.mp3
        ├── 599_xxxx.mp3
        └── ...
```

## 打包为 EXE

```bash
# 安装 PyInstaller
pip install pyinstaller

# 打包
pyinstaller --onefile --name BilibiliAudioDownloader src/downloader.py

# 输出的 EXE 在 dist 目录
```

## 项目结构

```
干杯/
├── .env                    # 环境变量（Cookie 等敏感配置，不提交到 Git）
├── .env.example            # 环境变量模板
├── src/                    # 源代码
│   ├── __init__.py
│   ├── downloader.py       # CLI 入口 & 主流程
│   ├── config.py           # 配置管理（Cookie、预设收藏夹、常量）
│   ├── bilibili_api.py     # B 站 API 封装（收藏夹列表、视频解析）
│   ├── converter.py        # m4a → mp3 音频转换
│   └── utils.py            # 通用工具（归档写入、失败记录）
├── tests/                  # 测试
│   └── test_downloader.py
├── docs/                   # 文档
├── output/                 # 下载输出
│   └── bili_downloads/
├── .gitignore
├── pyproject.toml
├── requirements.txt
└── README.md
```

## 依赖

- yt-dlp
- requests
- tqdm
- python-dotenv
- FFmpeg（单独安装，用于 m4a → mp3 转换）

## 注意事项

1. Cookie 有有效期，过期后需重新配置
2. 下载过程会被限流，建议设置合理的线程数
3. 尊重版权，勿将下载内容用于商业用途