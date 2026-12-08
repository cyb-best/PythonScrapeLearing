import requests
from bs4 import BeautifulSoup
headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
}

for start_num in range(0, 250, 25):
    # 发送请求
    response = requests.get(f"https://movie.douban.com/top250?start={start_num}", headers = headers)
    html = response.text

    # soup解析
    soup = BeautifulSoup(html, "html.parser")
    title_list = soup.find_all(name = "span", attrs = {"class": "title"})
    for title in title_list:
        text = title.text
        if '/' not in text:
            print(text)

