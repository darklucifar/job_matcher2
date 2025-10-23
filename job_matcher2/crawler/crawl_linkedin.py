# crawler/crawl_linkedin.py
from bs4 import BeautifulSoup
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

def crawl_linkedin(keyword, max_results=20, headless=True):
    options = Options()
# =============================================================================
#     if headless:
#         options.add_argument("--headless=new")
#     options.add_argument("--no-sandbox")
#     options.add_argument("--disable-dev-shm-usage")
#     options.add_argument("--disable-gpu")
#     options.add_argument("window-size=1200x800")
#     options.add_argument(
#         "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
#     )
# 
# =============================================================================
    driver = webdriver.Chrome(options=options)
    results = []

    try:
        url = f"https://www.linkedin.com/jobs/search/?keywords={keyword}"
        driver.get(url)
        time.sleep(5)  # 等待 JS 載入

        # 滾動載入更多職缺
        scroll_pause = 2
        last_height = driver.execute_script("return document.body.scrollHeight")
        for _ in range(3):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(scroll_pause)
            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height

        # 抓取職缺卡
        job_cards = driver.find_elements(By.CSS_SELECTOR, "ul.jobs-search__results-list li")
        count = 0
        for card in job_cards:
            if count >= max_results:
                break
            try:
                title_el = card.find_element(By.CSS_SELECTOR, "h3.base-search-card__title")
                company_el = card.find_element(By.CSS_SELECTOR, "h4.base-search-card__subtitle")
                link_el = card.find_element(By.CSS_SELECTOR, "a.base-card__full-link")

                title = title_el.text.strip()
                company = company_el.text.strip()
                link = link_el.get_attribute("href").strip()

                results.append({
                    "source": "LinkedIn",
                    "title": title,
                    "company": company,
                    "link": link,
                    "skill_tags": [],
                    "intro": ""
                })
                count += 1
            except Exception:
                continue

    except Exception as e:
        print("LinkedIn 爬蟲錯誤:", e)
    finally:
        driver.quit()

    return results