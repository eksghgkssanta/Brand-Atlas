"""
Amazon 상품 데이터 연동 인터페이스 (비활성)

기획서 원칙: Amazon 상품 데이터는 독립 추천·임베딩·장기 저장 이용 허가를 확인하기 전까지 쓰지 않는다.
허가가 확인되면 아래 함수를 구현해 products.csv / offers.csv 와 같은 형식의 dict 를 돌려주면 된다.
"""

ENABLED = False


def search_products(keywords, max_results=10):
    """키워드로 상품 후보를 찾는다 -> [{product_id, brand, name, ...}]"""
    raise NotImplementedError("Amazon 연동은 이용 조건 확인 전까지 비활성 상태입니다.")


def get_offers(product_ids):
    """현재 가격·배송비 -> [{product_id, market_country, currency, price, observed_at, ...}]"""
    raise NotImplementedError("Amazon 연동은 이용 조건 확인 전까지 비활성 상태입니다.")
