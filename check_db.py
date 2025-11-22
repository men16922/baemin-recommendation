from pymongo import MongoClient
import json

# MongoDB 연결
client = MongoClient(host="localhost", port=27017)
db = client.restaurant_db
collection = db.restaurant_info

# 모든 데이터 조회
print("=== MongoDB 데이터 확인 ===\n")
count = collection.count_documents({})
print(f"총 레스토랑 수: {count}\n")

# 각 레스토랑 정보 출력
for doc in collection.find():
    print(f"ID: {doc.get('_id')}")
    print(f"레스토랑: {doc.get('restaurant')}")
    print(f"URL: {doc.get('url')}")
    print(f"리뷰 수: {len(doc.get('reviews', []))}")
    print(f"첫 번째 리뷰 예시:")
    if doc.get('reviews'):
        first_review = doc['reviews'][0]
        print(f"  메뉴: {first_review.get('menus')}")
        print(f"  리뷰: {first_review.get('review_text')[:100]}...")
    print("-" * 80)
