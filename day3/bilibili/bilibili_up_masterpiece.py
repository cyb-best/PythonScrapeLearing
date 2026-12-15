from datetime import datetime, timedelta, timezone
import requests

TZ_BJ = timezone(timedelta(hours=8))


def format_duration(seconds: int) -> str:
    """将秒数格式化为 H小时M分S秒"""
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}小时{m}分{s}秒"


def format_pubdate(timestamp: int) -> str:
    """将时间戳格式化为北京时间 YYYY-MM-DD HH:MM:SS"""
    dt = datetime.fromtimestamp(timestamp, tz=TZ_BJ)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def fetch_masterpieces(vmid: int) -> list[dict]:
    """获取指定 UP 主主页的代表作列表"""
    url = "https://api.bilibili.com/x/space/masterpiece"
    params = {
        "vmid": vmid,
        "web_location": "333.1387",
    }
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Referer": f"https://space.bilibili.com/{vmid}",
    }

    response = requests.get(url, params=params, headers=headers, timeout=10)
    response.raise_for_status()
    json_data = response.json()

    if json_data.get("code") != 0:
        raise RuntimeError(f"接口返回异常: {json_data.get('message')} (code={json_data.get('code')})")

    items = json_data.get("data") or []
    results = []
    for item in items:
        stat = item.get("stat", {})
        results.append({
            "标题": item.get("title", ""),
            "包含视频数": item.get("videos", 0),
            "视频总时长": format_duration(item.get("duration", 0)),
            "发布日期": format_pubdate(item.get("pubdate", 0)),
            "观看次数": stat.get("view", 0),
            "弹幕条数": stat.get("danmaku", 0),
            "点赞数": stat.get("like", 0),
            "分享次数": stat.get("share", 0),
            "收藏数": stat.get("favorite", 0),
        })
    return results


def print_masterpieces(records: list[dict]) -> None:
    if not records:
        print("该 UP 主暂无代表作。")
        return

    for idx, record in enumerate(records):
        for key, value in record.items():
            print(f"{key}：{value}")
        if idx < len(records) - 1:
            print()  # 每条代表作之间空一行


if __name__ == "__main__":
    try:
        data = fetch_masterpieces(12890453)
        print_masterpieces(data)
    except requests.RequestException as e:
        print(f"网络请求失败: {e}")
    except Exception as e:
        print(f"运行出错: {type(e).__name__} - {e}")