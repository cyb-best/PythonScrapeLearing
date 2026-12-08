import requests
from lxml import etree

headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
}

for start_num in range(0, 250, 25):
    # 发送请求
    response = requests.get(f"https://movie.douban.com/top250?start={start_num}", headers = headers)
    html = response.text

    tree = etree.HTML(html)
    # 获取item集合
    item_list = tree.xpath("//div[@class='item']")
    # 遍历集合获取电影标题&评分
    for item in item_list:
        # 获取电影标题
        title_elements = item.xpath(".//div[@class='hd']/a/span[1]/text()")
        title = title_elements[0] if title_elements else None

        # 获取豆瓣评分
        score_elements = item.xpath(".//div[@class='bd']/div[1]/span[@class='rating_num']/text()")
        score = score_elements[0] if score_elements else None

        # 打印输出结果
        print(f"电影名称: {title}, 豆瓣评分: {score}")

