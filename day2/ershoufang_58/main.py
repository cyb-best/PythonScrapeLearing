import re
import requests
from lxml import etree


def parse_house_card(card):
    """
    解析单个二手房卡片节点，提取题目要求的 8 个字段。

    Args:
        card: lxml 解析出的单个房源 div 节点。

    Returns:
        dict: 包含标题、户型结构、面积、朝向、楼层、建造年份、小区、地址的字典。
    """
    # 1. 提取标题
    title_list = card.xpath(".//h3/text()")
    title = title_list[0].strip() if title_list else "暂无"

    # 2. 提取户型结构（多个 <span> 拼接，如 ['3', '室', '2', '厅', '2', '卫'] -> '3室2厅2卫'）
    layout_parts = card.xpath(
        ".//p[contains(@class, 'property-content-info-attribute')]/span/text()"
    )
    layout = "".join(part.strip() for part in layout_parts if part.strip()) or "暂无"

    # 3. 提取面积、朝向、楼层、建造年份（按文本特征归类，避免某字段缺失时发生下标错位）
    attr_texts = card.xpath(
        ".//div[@class='property-content-info']/p[@class='property-content-info-text']/text()"
    )
    area = orientation = floor = build_year = "暂无"

    for raw_text in attr_texts:
        text = raw_text.strip()
        if not text:
            continue

        if "㎡" in text or "平" in text:
            # 按题目示例提取纯数字面积（如 "89.07㎡" -> "89.07"）
            match = re.search(r"\d+(?:\.\d+)?", text)
            area = match.group() if match else text
        elif "层" in text:
            floor = text
        elif "年" in text:
            build_year = text
        elif any(direction in text for direction in ("东", "南", "西", "北")):
            orientation = text

    # 4. 提取小区名称
    community_list = card.xpath(".//p[@class='property-content-info-comm-name']/text()")
    community = community_list[0].strip() if community_list else "暂无"

    # 5. 提取地址（按题目示例用 "-" 拼接区域、商圈与具体路名）
    address_parts = card.xpath(
        ".//p[@class='property-content-info-comm-address']/span/text()"
    )
    address = "-".join(part.strip() for part in address_parts if part.strip()) or "暂无"

    # 每次调用都会返回一个全新字典，彻底避免引用覆盖问题，且键顺序与题目要求一致
    return {
        "标题": title,
        "户型结构": layout,
        "面积": area,
        "朝向": orientation,
        "楼层": floor,
        "建造年份": build_year,
        "小区": community,
        "地址": address,
    }


def scrape_58_houses(city_code="hz", cookie=""):
    """
    使用 XPath 抓取 58 同城指定城市二手房首页的房源列表。

    Args:
        city_code: 城市拼音缩写（如 "sz" 代表深圳、"hz" 代表杭州）。
        cookie: 浏览器 Network 面板获取的有效 Cookie 字符串（触发反爬或空数据时传入）。

    Returns:
        list[dict]: 当前页面所有房源信息的列表；请求失败时返回空列表。
    """
    url = f"https://{city_code}.58.com/ershoufang/"

    # 1. 构造请求头：模拟真实浏览器，按需附带 Cookie
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/158.0.0.0 Safari/537.36"
        )
    }
    if cookie:
        headers["Cookie"] = cookie

    # 2. 使用 Session 复用底层 TCP 连接，with 语句确保结束后自动释放资源
    with requests.Session() as session:
        session.headers.update(headers)
        try:
            # 设置 10 秒超时，防止网络无响应时程序卡死
            response = session.get(url, timeout=10)
            # 状态码为 4xx/5xx 时主动抛出 HTTPError
            response.raise_for_status()
            response.encoding = "utf-8"
        except requests.RequestException as e:
            print(f"请求失败，原因：{e}")
            return []  # 请求失败直接返回空列表，避免后续访问未定义的 response

    # 3. 将 HTML 字符串解析为 lxml 节点树
    tree = etree.HTML(response.text)
    if tree is None:
        print("页面内容为空，无法解析 HTML。")
        return []

    # 4. 定位所有二手房卡片节点并逐条解析
    house_cards = tree.xpath("//div[@tongji_tag='fcpc_ersflist_gzcount']")
    if not house_cards:
        print("未找到房源节点，可能触发了反爬验证，请尝试传入有效的 Cookie。")
        return []

    return [parse_house_card(card) for card in house_cards]


def print_houses(house_list):
    """按题目示例格式打印所有房源信息。"""
    print(f"找到 {len(house_list)} 条房屋信息\n")
    for house in house_list:
        for key, value in house.items():
            print(f"{key}：{value}")
        print("=" * 30)


if __name__ == "__main__":
    # 如需抓深圳，把 "hz" 改为 "sz"；若被反爬拦截，将浏览器复制的 Cookie 填入下方字符串
    cookie_str = ""
    houses = scrape_58_houses(city_code="hz", cookie=cookie_str)
    print_houses(houses)