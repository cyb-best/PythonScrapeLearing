import csv
import os
import random
import re
import time
import requests
from lxml import etree

# CSV 表头，顺序与题目要求保持一致
FIELDNAMES = ["标题", "户型结构", "面积", "朝向", "楼层", "建造年份", "小区", "地址", "页码"]


def parse_house_card(card, page):
    """解析单个二手房卡片节点，返回结构化字典。"""
    # 1. 标题
    title_list = card.xpath(".//h3/text()")
    title = title_list[0].strip() if title_list else "暂无"

    # 2. 户型结构
    layout_parts = card.xpath(
        ".//p[contains(@class, 'property-content-info-attribute')]/span/text()"
    )
    layout = "".join(part.strip() for part in layout_parts if part.strip()) or "暂无"

    # 3. 面积、朝向、楼层、建造年份
    attr_texts = card.xpath(
        ".//div[@class='property-content-info']/p[@class='property-content-info-text']/text()"
    )
    area = orientation = floor = build_year = "暂无"

    for raw_text in attr_texts:
        text = raw_text.strip()
        if not text:
            continue

        if "㎡" in text or "平" in text:
            match = re.search(r"\d+(?:\.\d+)?", text)
            area = match.group() if match else text
        elif "层" in text:
            floor = text
        elif "年" in text:
            build_year = text
        elif any(direction in text for direction in ("东", "南", "西", "北")):
            orientation = text

    # 4. 小区
    community_list = card.xpath(".//p[@class='property-content-info-comm-name']/text()")
    community = community_list[0].strip() if community_list else "暂无"

    # 5. 地址
    address_parts = card.xpath(
        ".//p[@class='property-content-info-comm-address']/span/text()"
    )
    address = "-".join(part.strip() for part in address_parts if part.strip()) or "暂无"

    return {
        "标题": title,
        "户型结构": layout,
        "面积": area,
        "朝向": orientation,
        "楼层": floor,
        "建造年份": build_year,
        "小区": community,
        "地址": address,
        "页码": page,
    }


def build_page_url(city_code, page):
    """根据城市缩写和页码构造目标 URL。"""
    if page == 1:
        return f"https://{city_code}.58.com/ershoufang/"
    return f"https://{city_code}.58.com/ershoufang/p{page}/"


def save_houses_to_csv(houses, csv_path):
    """将当前页数据追加写入 CSV（使用 utf-8-sig 防止 Excel 打开中文乱码）。"""
    file_exists = os.path.exists(csv_path) and os.path.getsize(csv_path) > 0
    with open(csv_path, mode="a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if not file_exists:
            writer.writeheader()
        writer.writerows(houses)


def scrape_58_pages(
    city_code="hz",
    start_page=1,
    end_page=25,
    cookie="",
    csv_path="hz_ershoufang.csv",
):
    """
    批量翻页抓取 58 同城二手房列表。

    Args:
        city_code: 城市拼音缩写（如 "hz"、"sz"）
        start_page: 起始页码（中断后可修改此参数实现断点续传）
        end_page: 结束页码（包含该页）
        cookie: 浏览器复制的有效 Cookie
        csv_path: 逐页保存结果的 CSV 文件路径
    """
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/158.0.0.0 Safari/537.36"
        )
    }
    if cookie:
        headers["Cookie"] = cookie

    all_houses = []
    # 简单去重集合：防止翻页期间有新房源插入，导致上一页末尾滑到下一页重复出现
    seen_keys = set()

    with requests.Session() as session:
        session.headers.update(headers)
        prev_url = ""

        for page in range(start_page, end_page + 1):
            url = build_page_url(city_code, page)

            # 模拟从上一页点击翻页的 Referer
            if prev_url:
                session.headers["Referer"] = prev_url

            print(f"正在抓取第 {page}/{end_page} 页：{url}")

            try:
                response = session.get(url, timeout=15)
                response.raise_for_status()
                response.encoding = "utf-8"
            except requests.RequestException as e:
                print(f"第 {page} 页请求失败，原因：{e}，已停止以便后续续传。")
                break

            tree = etree.HTML(response.text)
            if tree is None:
                print(f"第 {page} 页返回内容为空，已停止。")
                break

            house_cards = tree.xpath("//div[@tongji_tag='fcpc_ersflist_gzcount']")

            # 如果抓不到房源节点，打印页面标题判断是否触发了验证码或已到末页
            if not house_cards:
                page_title = tree.xpath("string(//title)").strip()
                print(
                    f"第 {page} 页未找到房源节点（页面标题：{page_title!r}，当前URL：{response.url}）。\n"
                    f"可能触发了安全验证或已到达最后一页，程序提前终止。"
                )
                break

            page_houses = []
            for card in house_cards:
                house = parse_house_card(card, page)
                dedup_key = (house["标题"], house["小区"], house["面积"], house["楼层"])
                if dedup_key not in seen_keys:
                    seen_keys.add(dedup_key)
                    page_houses.append(house)

            # 每抓完一页立刻落盘保存
            if page_houses:
                save_houses_to_csv(page_houses, csv_path)
                all_houses.extend(page_houses)

            print(f"第 {page} 页完成：提取 {len(house_cards)} 条，去重后写入 {len(page_houses)} 条。")
            prev_url = url

            # 礼貌休眠：最后一页抓完不需要再等
            if page < end_page:
                sleep_seconds = random.uniform(3.0, 6.0)
                print(f"等待 {sleep_seconds:.1f} 秒后抓取下一页...")
                time.sleep(sleep_seconds)

    return all_houses


if __name__ == "__main__":
    cookie_str = ""  # 若触发验证码，从浏览器 Network 面板复制最新 Cookie 填入

    # 调试建议：先设 end_page=3 跑通确认无误，再改成 25 跑全量
    houses = scrape_58_pages(
        city_code="sz",
        start_page=1,
        end_page=3,
        cookie=cookie_str,
        csv_path="sz_ershoufang.csv",
    )
    print(f"\n全部任务结束，本次共获取 {len(houses)} 条不重复房源信息。")