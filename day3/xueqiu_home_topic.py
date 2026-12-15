from curl_cffi import requests

url = "https://www.xueqiu.com/hot_event/list.json?count=10"

payload = {}
headers = {
  'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8,fr;q=0.7',
  'referer': 'https://www.xueqiu.com/',
  'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36',
  'Cookie': 'xq_a_token=b2ec1d2f21350152eebe1beb71b543eb7520e9fc; xqat=b2ec1d2f21350152eebe1beb71b543eb7520e9fc; xq_r_token=33cf12b596af0b9c488d620ddd524f06ceb7edd6; xq_id_token=; cookiesu=691797300448218; u=691797300448218; device_id=979ef954dabbbc496dc4b020da2732e8; Hm_lvt_1db88642e346389874251b5a1eded6e3=1797300449; Hm_lpvt_1db88642e346389874251b5a1eded6e3=1797300449; HMACCOUNT=56F78528B1B6371D; smidV2=2026121510072823cdd1c2415adc981310859d1579491a0010c420b28898fc0; .thumbcache_f24b8bbe5a5934237bbc0eda20c1b6e7=vmnoOZ+4VM2sGh093ncjfHEcUuI+5DN/T6K5or45gsVxeYwQHt7OH2NLij+jDQQsZJGvVlT7YqJxb6eZwntPFg%3D%3D'
}

# impersonate="chrome" 会自动模拟真实 Chrome 的 TLS 指纹
response = requests.get(url, headers=headers, impersonate="chrome")

try:
    json_data = response.json()
    hot_topic_list = json_data["list"]
    for topic in hot_topic_list:
        tag = topic["tag"].replace("#", "")
        print(tag)
except Exception as e:
    print(e)
