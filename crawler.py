import os
import re
import time
import urllib

import certifi
from bs4 import BeautifulSoup
from pymongo import MongoClient
from pymongo.server_api import ServerApi
from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException, TimeoutException, ElementNotInteractableException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from dotenv import load_dotenv

BASE_URL = 'https://www.yogiyo.co.kr/mobile/#/'
URL = [
    'https://www.yogiyo.co.kr/mobile/#/1007504/',
    'https://www.yogiyo.co.kr/mobile/#/1469982/',
    'https://www.yogiyo.co.kr/mobile/#/1057229/',
    'https://www.yogiyo.co.kr/mobile/#/1081224/',
    'https://www.yogiyo.co.kr/mobile/#/411340/',
    'https://www.yogiyo.co.kr/mobile/#/1443200/'
]


load_dotenv()
client = MongoClient(host="localhost", port=27017)
db = client.restaurant_db
collection = db.restaurant_info


def crawl_single_restaurant(restaurant_url):
    chrome_options = webdriver.ChromeOptions()
    prefs = {"profile.default_content_setting_values.geolocation": 2}
    chrome_options.add_experimental_option("prefs", prefs)
    chrome_options.add_argument('--headless')  # 헤드리스 모드
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')

    driver = webdriver.Chrome(options=chrome_options)

    try:
        # 주소 설정을 시도하되, 실패하면 건너뜀
        try:
            print("Navigating to base URL...")
            driver.get(BASE_URL)
            time.sleep(5)

            # 페이지 소스를 저장하여 디버깅
            print("Saving page source for debugging...")
            with open('debug_page.html', 'w', encoding='utf-8') as f:
                f.write(driver.page_source)
            print("Page source saved to debug_page.html")

            # 검색창 요소 찾아서 변수에 저장
            search_box = WebDriverWait(driver, 20).until(
                EC.visibility_of_element_located((By.XPATH, '//*[@id="search"]/div/form/input'))
            )

            # 검색어 입력
            my_address = '카카오판교'
            search_box.send_keys(my_address)

            # 검색 버튼 누르기
            search_btn = WebDriverWait(driver, 20).until(
                EC.visibility_of_element_located((By.XPATH, '//*[@id="button_search_address"]/button[2]'))
            )
            search_btn.click()
            time.sleep(5)

            # 검색 결과에서 주소 선택 - 여러 방법 시도
            address_found = False
            selectors = [
                (By.XPATH, '//ul[@class="search-list"]//li[1]'),
                (By.CSS_SELECTOR, 'ul.search-list li:first-child'),
                (By.XPATH, '//li[@class="ng-scope"][1]'),
                (By.XPATH, '//ul//li[1]'),
            ]

            for by, selector in selectors:
                try:
                    first_address = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((by, selector))
                    )
                    first_address.click()
                    address_found = True
                    print(f"Successfully clicked address using {by}={selector}")
                    break
                except TimeoutException:
                    continue

            if not address_found:
                print("Warning: Could not set address, proceeding anyway...")

            time.sleep(5)

        except Exception as e:
            print(f"Warning: Address setup failed: {e}. Proceeding to restaurant URL...")

        # 레스토랑 URL로 직접 이동
        print(f"Navigating to restaurant URL: {restaurant_url}")
        driver.get(restaurant_url)
        time.sleep(5)

    except Exception as e:
        print(f"Error during navigation: {e}")
        driver.quit()
        raise

    try:
        # 클린 리뷰 클릭
        print("Looking for clean review button...")
        clean_review_btn = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="content"]/div[2]/div[1]/ul/li[2]'))
        )
        print("Clean review button found, clicking...")
        # JavaScript로 직접 클릭
        driver.execute_script("arguments[0].scrollIntoView(true);", clean_review_btn)
        time.sleep(1)
        driver.execute_script("arguments[0].click();", clean_review_btn)
        time.sleep(3)

        # 모든 리뷰 로드 (최대 50배치까지)
        MAX_REVIEW_BATCHES = 50
        print(f"Loading reviews (max {MAX_REVIEW_BATCHES} batches)...")
        review_count = 0
        while review_count < MAX_REVIEW_BATCHES:
            try:
                more_btn = WebDriverWait(driver, 3).until(
                    EC.presence_of_element_located((By.XPATH, '//*[@id="review"]/li/a'))
                )
                # JavaScript로 직접 클릭 (ElementClickInterceptedException 방지)
                driver.execute_script("arguments[0].scrollIntoView(true);", more_btn)
                time.sleep(1)
                driver.execute_script("arguments[0].click();", more_btn)
                review_count += 1
                if review_count % 10 == 0:
                    print(f"Loaded {review_count} more review batches...")
                time.sleep(3)
            # 지정된 XPATH 요소를 찾을 수 없는 경우, webdriver 시간내에 조건이 만족되지 않을 경우, 요소가 클릭 가능한 상태가 아닐 경우
            except (NoSuchElementException, TimeoutException, ElementNotInteractableException):
                print(f"No more reviews to load. Total batches loaded: {review_count}")
                break

        if review_count >= MAX_REVIEW_BATCHES:
            print(f"Reached maximum batch limit ({MAX_REVIEW_BATCHES})")

        print("Parsing page content...")
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        restaurant_name = soup.select_one('#content > div.restaurant-detail.row.ng-scope > div.col-sm-8 > div.restaurant-info > div.restaurant-title > span')

        if not restaurant_name:
            print("Warning: Could not find restaurant name")
            restaurant_name = "Unknown"
        else:
            restaurant_name = restaurant_name.get_text(strip=True)
            print(f"Restaurant name: {restaurant_name}")

        reviews = soup.select('#review > li > p')
        review_texts = [review.get_text(strip=True) for review in reviews][1:]
        menus = soup.select('#review > li > div.order-items.ng-binding')
        all_menu = [menu.get_text(strip=True) for menu in menus]

        print(f"Found {len(review_texts)} review texts and {len(all_menu)} menus")

        # === 여기서부터 추가: 최대 10개까지만 사용 ===
        MAX_REVIEWS = 10
        review_pairs = list(zip(all_menu, review_texts))[:MAX_REVIEWS]
        print(f"Using {len(review_pairs)} reviews (limited to {MAX_REVIEWS})")
        # =======================================

        document = {
            "restaurant": restaurant_name,
            "url": restaurant_url,
            "reviews": []
        }

        # 기존 for 루프를 review_pairs 기준으로 변경
        for menu, text in review_pairs:
            document['reviews'].append({
                "menus": menu,
                "review_text": text
            })

        restaurant_id = re.findall(r'\d+', restaurant_url)[0]

        print(f"Successfully crawled {restaurant_name}: {len(document['reviews'])} reviews")

    except Exception as e:
        print(f"Error during crawling: {e}")
        raise
    finally:
        driver.quit()

    return [restaurant_id, document]


def crawl_urls():
    for i in range(len(URL)):
        key, document = crawl_single_restaurant(URL[i])
        result = collection.update_one({"_id": key}, {"$set": document}, upsert=True)
    return result


if __name__ == '__main__':
    crawl_urls()