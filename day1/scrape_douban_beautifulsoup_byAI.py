import random
import time
import requests
from bs4 import BeautifulSoup


def scrape_douban_top250():
    """爬取豆瓣电影 Top250 的中文电影名"""

    # 1. 伪装请求头：告诉网站“我是正常浏览器，不是爬虫脚本”
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/158.0.0.0 Safari/537.36"
        )
    }

    # 2. 创建一个列表，用来统一保存抓取到的所有电影名（方便以后存文件或做统计）
    all_movies = []

    # 3. 使用 Session（会话）对象：连续请求同一个网站时可以复用连接，速度更快
    # with 语句可以确保爬取结束后自动关闭连接，释放资源
    with requests.Session() as session:
        session.headers.update(headers)  # 统一给这个会话加上请求头

        # 4. 循环翻页：Top250 一共 10 页，每页 25 条
        # range(0, 250, 25) 会依次生成：0, 25, 50, 75, ..., 225
        for start_num in range(0, 250, 25):
            url = f"https://movie.douban.com/top250?start={start_num}"

            # 5. 发送网络请求，并用 try...except 捕获可能出现的网络异常
            try:
                # timeout=10 表示最多等 10 秒，防止网络卡死导致程序一直不动
                response = session.get(url, timeout=10)
                # 如果状态码不是 200（比如遇到 403 拒绝访问、404 找不到页面），主动抛出异常
                response.raise_for_status()
            except requests.RequestException as e:
                print(f"抓取失败（start={start_num}），原因：{e}")
                continue  # 这一页失败了就跳过，继续抓下一页，不让整个程序崩溃

            # 6. 用 BeautifulSoup 解析网页源码
            # 这里用 Python 内置的 html.parser；如果安装过 lxml，换成 "lxml" 会更快
            soup = BeautifulSoup(response.text, "html.parser")

            # 7. 找到页面上所有 class="title" 的 <span> 标签
            # 注意：因为 class 是 Python 关键字，所以这里必须写成 class_
            title_tags = soup.find_all("span", class_="title")

            # 8. 遍历找到的标题标签，筛选出中文名
            for tag in title_tags:
                # get_text(strip=True) 提取标签里的纯文本，并顺手去掉首尾多余的空格和换行
                title_text = tag.get_text(strip=True)

                # 豆瓣的英文/外文副标题前面都带有 "/"（例如 "/ The Shawshank Redemption"）
                # 所以只保留不包含 "/" 的文本，即中文主标题
                if "/" not in title_text:
                    all_movies.append(title_text)
                    print(f"第 {len(all_movies)} 名：{title_text}")

            # 9. 礼貌爬取：每抓完一页随机休息 1~2 秒，降低被网站反爬拦截的风险
            # 最后一页（start_num == 225）抓完就不用再等了
            if start_num < 225:
                time.sleep(random.uniform(1, 2))

    print(f"\n抓取完成！共获取 {len(all_movies)} 部电影。")
    return all_movies


# Python 规范写法：只有直接运行当前文件时，才会执行下面的代码
if __name__ == "__main__":
    scrape_douban_top250()