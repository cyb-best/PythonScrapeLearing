import re
import requests
from bs4 import BeautifulSoup
from lxml import etree


def get_bs_info_by_label(info_div, label_keyword):
    """
    【BeautifulSoup 辅助函数 - 修复版】
    兼容豆瓣 <div id="info"> 中的所有排版情况：
    1. 外层套了 <span> 的字段（如：作者、译者）
    2. 紧跟裸文本的字段（如：副标题、原作名）
    3. 紧跟 <a> 标签的字段（如：出版社、出品方）
    """
    if not info_div:
        return "无"

    # 1. 遍历所有 <span class="pl">，去掉里面所有空格和冒号后再比对关键词
    target_span = None
    for span in info_div.find_all("span", class_="pl"):
        clean_label = re.sub(r"[\s:：]+", "", span.get_text())
        if label_keyword in clean_label:
            target_span = span
            break

    if not target_span:
        return "无"

    # 2. 情况 A：被外层 <span> 包裹（豆瓣的“作者”“译者”通常是这种结构）
    if target_span.parent and target_span.parent.name == "span":
        # 提取外层 span 的全部文本，再把“作者”标签本身和冒号清掉
        full_text = target_span.parent.get_text(" ", strip=True)
        label_text = target_span.get_text(strip=True)
        value = full_text.replace(label_text, "", 1).lstrip(":： \n\t")
        # 把中间多余的换行和连续空格整理成单个空格
        value = re.sub(r"\s+", " ", value).strip()
        return value if value else "无"

    # 3. 情况 B：直接位于 <div id="info"> 下（如：副标题、出版社、出品方）
    # 向后遍历兄弟节点，一直收集到 <br> 换行标签为止
    parts = []
    for node in target_span.next_siblings:
        # 遇到 <br> 或下一个字段的标题就停止，防止串行抓到下一行的数据
        if getattr(node, "name", None) == "br":
            break
        if getattr(node, "name", None) == "span" and "pl" in (node.get("class") or []):
            break

        if isinstance(node, str):
            text = node.strip()
        else:
            text = node.get_text(" ", strip=True)

        if text:
            parts.append(text)

    value = " ".join(parts).lstrip(":： ").strip()
    return value if value else "无"


def get_xpath_info_by_label(tree, label_keywords):
    """
    【XPath 辅助函数】
    根据关键词列表（如 ["出版年", "出版时间"]）提取 <span> 后紧跟的纯文本。
    """
    # 动态拼接 contains 条件，兼容“出版年”和“出版时间”等不同写法
    conditions = " or ".join(f'contains(text(), "{kw}")' for kw in label_keywords)
    xpath_expr = f'//span[@class="pl" and ({conditions})]/following-sibling::text()[1]'

    result = tree.xpath(xpath_expr)
    return result[0].strip() if result and result[0].strip() else "无"


def scrape_douban_favorite_book(url):
    """
    使用 requests + BeautifulSoup + XPath + 正则表达式
    抓取指定豆瓣图书详情页的核心信息并格式化打印。
    """

    # 1. 构造请求头：伪装成正常浏览器，避免被反爬直接拦截
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/158.0.0.0 Safari/537.36"
        )
    }

    # 2. 发送网络请求（使用 Session 管理连接，with 语句确保自动关闭）
    with requests.Session() as session:
        session.headers.update(headers)
        try:
            response = session.get(url, timeout=10)
            response.raise_for_status()  # 状态码非 200 时主动抛出异常
        except requests.RequestException as e:
            print(f"获取书籍信息请求失败，原因：{e}")
            return None  # 请求失败直接结束函数，防止后续解析报错

    html = response.text

    # 3. 用字典存储所有字段，结构清晰且不易错位
    book_info = {}

    # =========================================================================
    # 第一部分：使用 BeautifulSoup 提取（书名、作者、出版社、出品方、副标题）
    # =========================================================================
    soup = BeautifulSoup(html, "html.parser")

    # 书名
    title_tag = soup.find("span", attrs={"property": "v:itemreviewed"})
    title = title_tag.get_text(strip=True) if title_tag else "无"
    book_info["书名"] = f"《{title}》" if title != "无" else "无"

    # 先锁定书籍基础信息区 <div id="info">，缩小查找范围
    info_div = soup.find("div", id="info")
    book_info["作者"] = get_bs_info_by_label(info_div, "作者")
    book_info["出版社"] = get_bs_info_by_label(info_div, "出版社")
    book_info["出品方"] = get_bs_info_by_label(info_div, "出品方")
    # 提取副标题（优先从顶部 <span property="v:subtitle"> 获取，没有再从 info_div 里兜底）
    subtitle_tag = soup.find("span", attrs={"property": "v:subtitle"})
    if subtitle_tag:
        book_info["副标题"] = subtitle_tag.get_text(strip=True)
    else:
        book_info["副标题"] = get_bs_info_by_label(info_div, "副标题")

    # =========================================================================
    # 第二部分：使用 XPath 提取（出版年、页数、定价、豆瓣评分、评价人数、短评数量）
    # =========================================================================
    tree = etree.HTML(html)

    # 出版年（同时兼容网页上写“出版年”或“出版时间”的情况）
    book_info["出版年"] = get_xpath_info_by_label(tree, ["出版年", "出版时间"])
    book_info["页数"] = get_xpath_info_by_label(tree, ["页数"])
    book_info["定价"] = get_xpath_info_by_label(tree, ["定价"])

    # 豆瓣评分（注意去掉前后多余空格）
    score_res = tree.xpath('//strong[contains(@class, "rating_num")]/text()')
    book_info["豆瓣评分"] = score_res[0].strip() if score_res and score_res[0].strip() else "无"

    # 评价人数
    votes_res = tree.xpath('//span[@property="v:votes"]/text()')
    book_info["评价人数"] = votes_res[0].strip() if votes_res else "无"

    # 短评数量（先用 XPath 拿文本，再用 re 提取其中的纯数字）
    comments_res = tree.xpath('//div[@class="mod-hd"]/h2/span[@class="pl"]/a/text()')
    if comments_res:
        match = re.search(r"\d+", comments_res[0])
        book_info["短评数量"] = match.group() if match else "无"
    else:
        book_info["短评数量"] = "无"

    # =========================================================================
    # 第三部分：按指定格式打印结果
    # =========================================================================
    for key, value in book_info.items():
        print(f"{key}：{value}")

    return book_info


if __name__ == "__main__":
    # 将 URL 作为参数传入，以后换任意一本豆瓣图书的链接都能直接复用
    # target_url = "https://book.douban.com/subject/10594787/"
    target_url = "https://book.douban.com/subject/2567698/"
    scrape_douban_favorite_book(target_url)