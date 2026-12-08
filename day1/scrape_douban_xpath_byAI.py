import random
import time
import requests
from lxml import etree


def scrape_douban_top250():
    """使用 requests + XPath 爬取豆瓣电影 Top250 的中文片名和评分"""

    # 1. 请求头：模拟正常浏览器访问，避免被直接拦截
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/158.0.0.0 Safari/537.36"
        )
    }

    # 2. 用来保存所有电影数据（每部电影存成一个字典，方便后续导出表格）
    movies = []

    # 3. 使用 Session 复用底层连接，with 语句保证结束后自动释放资源
    with requests.Session() as session:
        session.headers.update(headers)

        # 4. 循环翻页：Top250 共 10 页，每页 25 条，start 依次为 0, 25, ..., 225
        for start_num in range(0, 250, 25):
            url = f"https://movie.douban.com/top250?start={start_num}"

            # 5. 发送请求并捕获网络/状态码异常
            try:
                # 设置 10 秒超时，防止网络无响应时程序卡死
                response = session.get(url, timeout=10)
                # 状态码非 200 时主动抛出异常（如 403、418、500）
                response.raise_for_status()
            except requests.RequestException as e:
                print(f"第 {start_num // 25 + 1} 页请求失败，原因：{e}")
                continue  # 当前页失败则跳过，继续抓下一页

            # 6. 将 HTML 字符串解析为 lxml 节点树，供 XPath 查询
            tree = etree.HTML(response.text)

            # 7. 全局查找（//）：定位当前页所有的电影卡片节点（每页 25 个）
            item_list = tree.xpath("//div[@class='item']")

            # 8. 遍历每个电影卡片，在卡片内部用相对路径（.//）精准提取字段
            for item in item_list:
                # 提取中文主标题：取当前卡片内第 1 个 class='title' 的 span 文本
                title_elements = item.xpath(".//span[@class='title'][1]/text()")
                title = title_elements[0].strip() if title_elements else None

                # 提取豆瓣评分：rating_num 在卡片内唯一，直接定位更抗改版
                score_elements = item.xpath(".//span[@class='rating_num']/text()")
                score = score_elements[0].strip() if score_elements else None

                # 存入列表并打印
                movies.append({"title": title, "score": score})
                print(f"第 {len(movies):03d} 名 | 电影名称: {title} | 豆瓣评分: {score}")

            # 9. 礼貌爬取：每抓完一页随机休眠 1~2 秒，最后一页抓完无需等待
            if start_num < 225:
                time.sleep(random.uniform(1, 2))

    print(f"\n抓取完成！共获取 {len(movies)} 条电影数据。")
    return movies


if __name__ == "__main__":
    scrape_douban_top250()