import sys
import os

# 将脚本目录添加到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 模拟用户输入和下载逻辑

def test_input_parsing():
    print("测试输入解析逻辑：")
    
    # 模拟输入处理函数
    def parse_input(choice_input):
        if '.' in choice_input:
            try:
                choice_part, count_part = choice_input.split('.', 1)
                choice = choice_part.strip()
                
                if count_part.lower() == 'all':
                    download_count = None
                else:
                    download_count = int(count_part)
            except ValueError:
                return "错误", None, None
        else:
            choice = choice_input.strip()
            download_count = None
        return choice, download_count
    
    test_cases = [
        "1",
        "1.all",
        "1.50",
        "3.22",
        "2"
    ]
    
    for test_input in test_cases:
        choice, download_count = parse_input(test_input)
        if choice != "错误":
            print(f"输入: {test_input} -> 选择: {choice}, 数量: {download_count if download_count else '全部'}")
        else:
            print(f"输入: {test_input} -> 解析错误")

def test_download_order():
    print("\n测试下载顺序逻辑：")
    
    # 模拟视频列表（假设从API获取的顺序是：最早收藏到最新收藏）
    api_video_urls = [f"video_url_{i}" for i in range(10)]  # 0是最早收藏，9是最新收藏
    print(f"API返回的顺序（最早到最新）: {api_video_urls}")
    
    # 反转列表
    video_urls = api_video_urls.copy()
    video_urls.reverse()
    print(f"反转后的顺序（最新到最早）: {video_urls}")
    
    # 测试下载数量
    download_count = 5
    selected_videos = video_urls[:download_count]
    print(f"下载前{download_count}个（最新收藏的{download_count}个）: {selected_videos}")
    
    # 测试编号
    total_videos = len(video_urls)
    for idx, vurl in enumerate(selected_videos, start=1):
        seq = 600 - idx + 1  # 从600开始递减
        print(f"视频: {vurl} -> 序号: {seq}")

if __name__ == "__main__":
    test_input_parsing()
    test_download_order()
