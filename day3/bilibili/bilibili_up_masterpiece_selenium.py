from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.service import Service


def get_clean_text(element) -> str:
    """优先取可见文本，若被弹窗遮挡则回退读取 DOM 文本"""
    text = element.text.strip()
    if not text:
        text = (element.get_attribute("textContent") or "").strip()
    return text


def fetch_masterpieces_by_selenium(vmid: int, headless: bool = False) -> list[dict]:
    url = f"https://space.bilibili.com/{vmid}"

    options = Options()
    options.add_argument("--window-size=1920,1080")
    # 降低自动化特征被网站识别的概率
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    if headless:
        options.add_argument("--headless=new")
    print("1. 正在启动 Chrome（可能正在检查/下载驱动）...", flush=True)
    service = Service(executable_path="/Users/chengangang/Desktop/MyDir/chromedriver-mac-arm64/chromedriver")
    driver = webdriver.Chrome(service=service, options=options)
    try:
        print("2. 正在打开 B 站主页...", flush=True)
        driver.get(url)

        # 1. 显式等待“代表作”模块及其中的视频卡片渲染完成
        # 思路：先找文字为“代表作”的标题节点，再向上找包含 .bili-video-card 的最近父容器
        print("3. 页面已打开，正在等待“代表作”模块渲染...", flush=True)
        section_xpath = (
            '//*[normalize-space(text())="代表作"]'
            '/ancestor::*[.//*[contains(@class, "bili-video-card")]][1]'
        )
        section = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.XPATH, section_xpath))
        )
        print("4. 已定位到“代表作”模块，正在提取数据...", flush=True)
        # 2. 提取该模块下的所有视频卡片
        cards = section.find_elements(By.CSS_SELECTOR, ".bili-video-card")
        results = []

        for card in cards:
            # 标题：优先取 title 属性或 textContent，避免被 CSS 省略号截断
            title_el = card.find_element(By.CSS_SELECTOR, ".bili-video-card__title a")
            title = (
                title_el.get_attribute("title")
                or get_clean_text(title_el)
            ).strip()

            # 封面底部的统计项：依次为 播放次数、弹幕数、视频总时长
            stat_els = card.find_elements(
                By.CSS_SELECTOR, ".bili-cover-card__stats .bili-cover-card__stat"
            )
            stats = [get_clean_text(el) for el in stat_els]

            views = stats[0] if len(stats) > 0 else ""
            danmaku = stats[1] if len(stats) > 1 else ""
            duration = stats[-1] if len(stats) > 2 else ""

            results.append({
                "title": title,
                "views": views,
                "danmaku": danmaku,
                "duration": duration,
            })

        return results
    finally:
        driver.quit()


def print_results(items: list[dict]) -> None:
    print(f"共有 {len(items)} 个代表作")
    for item in items:
        print()
        print(f"标题：{item['title']}")
        print(f"播放次数：{item['views']}")
        print(f"弹幕数：{item['danmaku']}")
        print(f"视频总时长：{item['duration']}")


if __name__ == "__main__":
    try:
        data = fetch_masterpieces_by_selenium(523995133, headless=False)
        print_results(data)
    except TimeoutException:
        print("等待超时：未找到“代表作”模块（可能该 UP 主未设置代表作、网络较慢或触发了验证）。")