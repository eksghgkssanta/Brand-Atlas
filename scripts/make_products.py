"""
제품 레이어: 공식몰에서 수집한 원본(data/raw/official_products_*.json) -> 정규화 테이블 + 제품 근거 문서

출력 (기획서 07. 데이터 구조 설계)
  data/brands_atlas.jsonl   brand_id, name, origin_country, founded_year, official_url, (위키백과 매칭)
  data/products.csv         product_id, brand_id, sku, category, material, bag_type, weight_g, strap_type, ...
  data/offers.csv           product_id, market_country, currency, price, shipping, tax, fx_rate, total_krw, observed_at, seller, source_id
  data/sources.csv          source_id, url, publisher, source_type, rights_status, retrieved_at, notes
  data/product_docs.jsonl   제품 1개 = 근거 문서 1개 (RAG 검색용, 제조사 표기임을 명시)

원칙
  - 페이지에 없는 값은 unknown/빈칸으로 두고 추측으로 채우지 않는다.
  - 가격은 시장·통화·기준일과 함께 저장하고, 원화 환산값(total_krw)은 배송비·관세를 포함하지 않는다고 표시한다.

실행:  py -3.12 scripts/make_products.py
"""

import csv
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
RAW = sorted((DATA / "raw").glob("official_products_*.json"))[-1]

PRODUCT_FIELDS = ["product_id", "brand_id", "brand", "name", "sku", "category", "bag_type", "material", "material_class",
                  "lining", "dimensions_cm", "weight_g", "strap", "strap_class", "closure", "closure_class",
                  "water_resistance", "water_class", "construction", "durability_claim", "bike_claim",
                  "warranty", "warranty_class", "other_claims", "stock", "source_id", "source_type"]
OFFER_FIELDS = ["product_id", "market_country", "currency", "price", "price_type", "shipping", "tax", "fx_rate",
                "total_krw", "observed_at", "seller", "source_id", "note"]
SOURCE_FIELDS = ["source_id", "url", "publisher", "source_type", "rights_status", "retrieved_at", "notes"]


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def product_doc(p, brand, offers):
    """구조화 정보 -> 근거 문서 (LLM 이 읽을 한국어 문장, 모르는 값은 '미확인'으로 명시)"""
    def v(x):
        """모르는 값은 '미확인'. 'unknown (이유)' 처럼 설명이 붙은 값도 영어 unknown 이 본문에 새지 않게 '미확인 (이유)' 로 쓴다"""
        s = "" if x is None else str(x)
        if s in ("", "unknown"):
            return "미확인"
        return "미확인" + s[len("unknown"):] if s.startswith("unknown") else s
    price = "; ".join(f"{o['market_country']} {o['price']:,} {o['currency']} ({o['price_type']}, 약 {o['total_krw']:,}원, "
                      f"{o['observed_at']} 기준, 배송비·관세 미포함)" for o in offers) or "미확인"
    lines = [
        f"[제품: {brand['name']} ({brand['name_ko']}) {p['name']} | 브랜드 국가: {brand['origin_country']} | "
        f"종류: {p['bag_type']} | 근거 유형: 제조사 공식몰 표기]",
        f"소재: {v(p['material'])}. 안감: {v(p['lining'])}. 크기(cm): {v(p['dimensions_cm'])}. "
        f"무게: {str(p['weight_g']) + 'g' if p['weight_g'] else '미확인'}.",
        f"스트랩·착용: {v(p['strap'])}. 여밈: {v(p['closure'])}. 방수·발수: {v(p['water_resistance'])}.",
        f"구조·봉제: {', '.join(p['construction']) if p['construction'] else '미확인'}.",
    ]
    if p["durability_claim"]:
        lines.append(f"내구성 관련 제조사 문구: {p['durability_claim']}.")
    if p["bike_claim"]:
        lines.append(f"자전거 관련 제조사 문구: {p['bike_claim']}.")
    lines.append(f"보증·수선: {v(p['warranty'])}.")
    if p["other_claims"]:
        lines.append(f"기타: {p['other_claims']}.")
    lines.append(f"가격: {price}. 재고(수집 시점): {v(p['stock'])}.")
    return "\n".join(lines)


def main():
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    day, fx = raw["retrieved_at"], raw["fx"]
    # 추가 제품(data/raw/added/*.json)을 같은 형식으로 바꿔 합친다 (scripts/added_products.py)
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from added_products import load_added
    add_brands, add_products, add_fx = load_added()
    raw["brands"] = raw["brands"] + [b for b in add_brands if b["brand_id"] not in {x["brand_id"] for x in raw["brands"]}]
    raw["products"] = raw["products"] + add_products
    fx = {**fx, **add_fx}
    brands = {b["brand_id"]: b for b in raw["brands"]}

    products, offers, sources, docs = [], [], [], []
    for b in raw["brands"]:
        sources.append({"source_id": f"SRC_{b['brand_id']}_HOME", "url": b["official_url"], "publisher": b["name"],
                        "source_type": "manufacturer_official", "rights_status": "공개 페이지 인용(사실 정보·출처 표기)",
                        "retrieved_at": day, "notes": b.get("note", "")})
    sources.append({"source_id": "SRC_FX", "url": "https://www.etoday.co.kr/market/exchange-rates?varCurCd=EUR ; "
                    "https://www.boj.or.jp/en/statistics/market/forex/fxdaily/fxlist/fx261214.pdf",
                    "publisher": "하나은행 고시(이투데이), 일본은행", "source_type": "exchange_rate",
                    "rights_status": "공개 통계", "retrieved_at": day, "notes": fx["JPY"]["note"]})

    for p in raw["products"]:
        sid = f"SRC_{p['product_id']}"
        brand = brands[p["brand_id"]]
        sources.append({"source_id": sid, "url": p["url"], "publisher": f"{brand['name']} 공식몰",
                        "source_type": "manufacturer_claim", "rights_status": "공개 페이지의 사실 정보 요약(원문 복제 아님)",
                        "retrieved_at": day, "notes": f"재고 {p['stock']}"})
        p_offers = []
        for o in p["offers"]:
            rate = fx[o["currency"]]["rate"]
            p_offers.append({"product_id": p["product_id"], "market_country": o["market"], "currency": o["currency"],
                             "price": o["price"], "price_type": o["price_type"], "shipping": o["shipping"],
                             "tax": o["tax"], "fx_rate": rate, "total_krw": round(o["price"] * rate),
                             "observed_at": day, "seller": o["seller"], "source_id": sid,
                             "note": "원화 환산값은 배송비·관세 미포함" + (f" / 환율: {fx[o['currency']]['note']}" if o["currency"] != "KRW" else "")})
        offers += p_offers
        row = {k: p.get(k, "") for k in PRODUCT_FIELDS}
        row.update(brand=brand["name"], category="bag", source_id=sid, source_type="manufacturer_claim",
                   construction=" | ".join(p["construction"]), weight_g=p["weight_g"] or "")
        products.append(row)
        docs.append({"id": f"PROD_{p['product_id']}", "page_content": product_doc(p, brand, p_offers),
                     "metadata": {"doc_type": "제품스펙", "section_type": "제품스펙", "section": "제품 스펙",
                                  "product_id": p["product_id"], "brand_id": p["brand_id"],
                                  "brand": brand["name"], "brand_ko": brand["name_ko"],
                                  "country": brand["origin_country"],
                                  "market": p_offers[0]["market_country"] if p_offers else "unknown",
                                  "source_type": "manufacturer_claim", "source": p["url"], "source_id": sid,
                                  "retrieved_at": day, "lang": "ko", "is_bag": True}})

    # 브랜드 공식몰 카드: 수집한 제품들로부터 '이 브랜드가 공식몰에서 파는 것'을 사실 위주로 요약
    for bid, b in brands.items():
        ps = [p for p in raw["products"] if p["brand_id"] == bid]
        prices = [o for p in ps for o in offers if o["product_id"] == p["product_id"]]
        mats = sorted({p["material"].split(" (")[0] for p in ps if p["material_class"] != "unknown"})
        text = (f"[브랜드: {b['name']} ({b['name_ko']}) | 국가: {b['origin_country']} | 섹션: 공식몰 정보]\n"
                f"{b['name_ko']}({b['name']})의 공식몰에서 수집한 가방 {len(ps)}종: "
                + ", ".join(f"{p['name']}({p['bag_type']})" for p in ps) + ". "
                + (f"소재: {', '.join(mats)}. " if mats else "소재: 공식몰에 표기 없음. ")
                + (f"가격대: 약 {min(o['total_krw'] for o in prices):,}~{max(o['total_krw'] for o in prices):,}원"
                   f"({prices[0]['market_country']} 공식몰, 원화 환산, 배송비·관세 미포함). " if prices else "가격: 미확인. ")
                + f"보증·수선: {ps[0]['warranty']}. "
                + (f"참고: {b['note']}." if b.get("note") else ""))
        docs.append({"id": f"BRAND_{bid}", "page_content": text,
                     "metadata": {"doc_type": "브랜드공식", "section_type": "프로필", "section": "공식몰 정보",
                                  "brand_id": bid, "brand": b["name"], "brand_ko": b["name_ko"],
                                  "country": b["origin_country"], "source_type": "manufacturer_official",
                                  "source": b["official_url"], "source_id": f"SRC_{bid}_HOME",
                                  "retrieved_at": day, "lang": "ko", "is_bag": True}})

    with (DATA / "brands_atlas.jsonl").open("w", encoding="utf-8") as f:
        for b in raw["brands"]:
            f.write(json.dumps(b, ensure_ascii=False) + "\n")
    write_csv(DATA / "products.csv", PRODUCT_FIELDS, products)
    write_csv(DATA / "offers.csv", OFFER_FIELDS, offers)
    write_csv(DATA / "sources.csv", SOURCE_FIELDS, sources)
    with (DATA / "product_docs.jsonl").open("w", encoding="utf-8") as f:
        for d in docs:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(f"브랜드 {len(brands)}개, 제품 {len(products)}개, 가격 {len(offers)}행, 출처 {len(sources)}개, 제품 문서 {len(docs)}개")


if __name__ == "__main__":
    main()
