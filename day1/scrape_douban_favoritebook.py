'''
请你使用BeautifulSoup，提取出详情页的以下信息：书名、作者、出版社、出品方、副标题；
使用XPath，提取出详情页的以下信息：出版日期、页数、定价、豆瓣评分、评价人数、短评数量；
使用re进行正则匹配，提取出短评数量中的数字部分。
提取出对应信息后，请你按照以下格式示例进行打印：
书名：《三体全集》
作者：刘慈欣
出版社：重庆出版社
出品方：科幻世界
副标题：地球往事三部曲
出版年：2012-1
页数：1285
定价：168.00元
豆瓣评分：9.5
评价人数：207651
短评数量：32420
'''
import re
import requests
from bs4 import BeautifulSoup
from lxml import etree


def scrape_douban_favorite_book():
    """使用 requests + BeautifulSoup + XPath + 正则表达式 爬取豆瓣某本书的指定信息"""

    # 1. 请求头：模拟正常浏览器访问，避免被直接拦截
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/158.0.0.0 Safari/537.36"
        )
    }

    # 2. 用来保存相关信息
    book_info = []

    # 3. 使用 Session 复用底层连接，with 语句保证结束后自动释放资源
    with requests.Session() as session:
        session.headers.update(headers)
        url = "https://book.douban.com/subject/10594787/"

        # 5. 发送请求并捕获网络/状态码异常
        try:
            # 设置 10 秒超时，防止网络无响应时程序卡死
            response = session.get(url, timeout=10)
            # 状态码非 200 时主动抛出异常（如 403、418、500）
            response.raise_for_status()
        except requests.RequestException as e:
            print(f"获取书籍信息请求失败，原因：{e}")
    # 6. 请你使用BeautifulSoup，提取出详情页的以下信息：书名、作者、出版社、出品方；
    soup = BeautifulSoup(response.text, "html.parser")
    ## 书名
    title = soup.find(name='span', attrs={"property": "v:itemreviewed"}).text
    book_info.append(title)
    ## 作者
    author = soup.find(name='div', attrs={"id": "info"}).find(name='a').text
    book_info.append(author)
    ## 出版社
    publish = soup.find(name='div', attrs={"id": "info"}).find(name='a', attrs={"href": "https://book.douban.com/press/2413"}).text
    book_info.append(publish)
    ## 出品方
    publish_people = soup.find(name='div', attrs={"id": "info"}).find(name='a', attrs={"href": "https://book.douban.com/producers/3"}).text
    book_info.append(publish_people)

    # 7. 使用XPath，提取出详情页的以下信息：出版日期、页数、定价、豆瓣评分、评价人数、短评数量；
    tree = etree.HTML(response.text)
    ## 出版日期
    result = tree.xpath('//span[@class="pl" and contains(text(), "出版时间")]/following-sibling::text()[1]')
    publish_date = result[0].strip() if result else None
    book_info.append(publish_date)
    ## 页数
    result = tree.xpath('//span[@class="pl" and contains(text(), "页数")]/following-sibling::text()[1]')
    page_num = result[0].strip() if result else None
    book_info.append(page_num)
    ## 定价
    result = tree.xpath('//span[@class="pl" and contains(text(), "定价")]/following-sibling::text()[1]')
    amount = result[0].strip() if result else None
    book_info.append(amount)
    ## 豆瓣评分
    douban_score = tree.xpath('//strong[@class="ll rating_num"]/text()')
    book_info.append(douban_score[0])
    ## 评价人数
    people_num = tree.xpath('//div[@class="rating_sum"]/span/a/span[@property="v:votes"]/text()')
    book_info.append(people_num[0])
    ## 短评数量
    result = tree.xpath('//div[@class="mod-hd"]/h2/span[@class="pl"]/a/text()')
    ## 使用re进行正则匹配，提取出短评数量中的数字部分。
    if result:
        match = re.search(r'\d+', result[0])
        comments_num = match.group() if match else None
    else:
        comments_num = None
    book_info.append(comments_num)
    # 提取出对应信息后，请你按照以下格式示例进行打印：
    # 书名：《三体全集》
    # 作者：刘慈欣
    # 出版社：重庆出版社
    # 出品方：科幻世界
    # 出版年：2012-1
    # 页数：1285
    # 定价：168.00元
    # 豆瓣评分：9.5
    # 评价人数：207651
    # 短评数量：32420
    print("书名：", book_info[0])
    print("作者：", book_info[1])
    print("出版社：", book_info[2])
    print("出品方：", book_info[3])
    print("出版年：", book_info[4])
    print("页数：", book_info[5])
    print("定价：", book_info[6])
    print("豆瓣评分：", book_info[7])
    print("评价人数：", book_info[8])
    print("短评数量：", book_info[9])




if __name__ == "__main__":
    scrape_douban_favorite_book()