"""
추가 제품(data/raw/added/*.json) -> 기존 raw 형식(brands/products)으로 바꾸는 규칙

추가 파일은 항목마다 {"brand": {...}, "product": {...}} 로 평평하게 적혀 있어서,
make_products.py 가 쓰는 형식(brand_id, product_id, offers[], *_class 분류값)으로 옮긴다.
- 값은 파일에 적힌 그대로 쓰고, 분류값(material_class 등)만 규칙으로 정한다. 애매하면 unknown.
- 환율: 유럽중앙은행 기준환율(Frankfurter API, 2026-12-18)로 만든 교차환율. EUR 은 기존 표의 환율을 그대로 쓴다.
"""

import json
import re
from pathlib import Path

ADDED_DIR = Path(__file__).resolve().parent.parent / "data" / "raw" / "added"

# 원화 1단위당 환율 (KRW/외화). 출처: Frankfurter(ECB 기준환율) 2026-12-18, EUR 기준 교차환율 = KRW 1439.74 / 해당 통화
EXTRA_FX = {
    "EUR": {"rate": 1438.89, "observed_at": "2026-12-17",
            "note": "EUR/KRW 1,438.89 (하나은행 고시 환율, 이투데이, 2026-12-17)"},
    "USD": {"rate": round(1439.74 / 1.0704, 2), "observed_at": "2026-12-18",
            "note": "교차환율 추정치 = EUR/KRW 1,439.74 ÷ EUR/USD 1.0704 (유럽중앙은행 기준환율, Frankfurter API, 2026-12-18). 은행 고시 환율이 아님"},
    "GBP": {"rate": round(1439.74 / 0.83648, 2), "observed_at": "2026-12-18",
            "note": "교차환율 추정치 = EUR/KRW 1,439.74 ÷ EUR/GBP 0.83648 (유럽중앙은행 기준환율, Frankfurter API, 2026-12-18). 은행 고시 환율이 아님"},
    "AUD": {"rate": round(1439.74 / 1.6548, 2), "observed_at": "2026-12-18",
            "note": "교차환율 추정치 = EUR/KRW 1,439.74 ÷ EUR/AUD 1.6548 (유럽중앙은행 기준환율, Frankfurter API, 2026-12-18). 은행 고시 환율이 아님"},
}
MARKET = {"KRW": "대한민국", "USD": "미국", "GBP": "영국", "EUR": "유럽(EUR)", "AUD": "호주"}
BAG_TYPE = {"토트": "토트백", "숄더": "숄더백", "메신저": "메신저백"}

LEATHER = re.compile(r"leather|calf|suede|bovine|nappa|cowhide|가죽|카프|소가죽|스웨이드", re.I)
FAUX = re.compile(r"polyurethane|faux|vegan|synthetic leather|인조|합성|\bPU\b", re.I)
TEXTILE = re.compile(r"nylon|polyester|polyamide|\bPES\b|cotton|canvas|fabric|웨빙|나일론|폴리|캔버스|코튼|면직|면화", re.I)


def material_class(text):
    t = text or ""
    if not t:
        return "unknown"
    leather, textile = bool(LEATHER.search(t)), bool(TEXTILE.search(t))
    if FAUX.search(t) and not textile:
        return "faux_leather"      # '95% Nylon + 5% PU' 처럼 원단에 PU 코팅이 섞인 경우는 원단으로 본다
    if leather and textile:
        return "unknown"          # 가죽+원단 혼합은 어느 쪽 조건에도 단정하지 않는다
    if leather:
        return "genuine_leather"
    if textile:
        return "synthetic_textile"
    return "unknown"             # 알루미늄 등


def strap_class(bag_type, strap):
    s = (strap or "").lower()
    if not s:
        return "unknown"
    if "chain" in s or "체인" in s:
        return "chain"
    adjustable = bool(re.search(r"adjust|조절", s))
    if bag_type == "백팩":
        return "backpack_padded" if re.search(r"pad|패딩|cushion|쿠션|ergonom|suspension|airstripes|통기|shoulder|숄더|어깨", s) else "unknown"
    if bag_type == "메신저":
        return "messenger_adjustable" if adjustable else "unknown"
    if adjustable and re.search(r"cross|크로스|detach|removable|탈", s):
        return "crossbody_adjustable"
    if bag_type == "크로스백" and adjustable:
        return "crossbody_adjustable"
    if adjustable and re.search(r"shoulder|숄더", s):
        return "shoulder_adjustable"
    if re.search(r"handle|손잡이", s) and not re.search(r"strap|스트랩", s):
        return "handles_only"
    return "unknown"


def closure_class(closure):
    c = (closure or "").lower()
    if re.search(r"zip|지퍼", c):
        return "zipper"
    if re.search(r"magnet|마그네|snap|스냅", c):
        return "magnetic"
    if re.search(r"lock|flap|buckle|락|잠금장치|버클", c):
        return "flap_hook"
    return "unknown"


def water_class(text):
    t = (text or "").lower()
    if not t:
        return "unknown"
    if re.search(r"water-?resistant|water repellent|weather-?resistant|dwr|발수|방수", t):
        return "claimed"           # 제조사가 방수·발수 처리를 표기 (등급 표기는 대부분 없음)
    if re.search(r"비로부터|rain|젖|피하|avoid", t):
        return "warns_rain"
    return "unknown"


def warranty_class(text):
    t = (text or "").lower()
    if not t or t.startswith("보증 기간 표기 없음") and "수선" not in t:
        return "unknown"
    if re.search(r"24[ -]?month|2[ -]?year|2년|two[ -]year", t):
        return "2y"
    if re.search(r"3[ -]?year|36[ -]?month|three[ -]year|3년", t):
        return "3y"
    if "lifetime" in t or "평생" in t:
        return "lifetime"
    if re.search(r"12[ -]?month|1[ -]?year|1년|12개월", t):
        return "1y"
    if re.search(r"수선|repair", t):
        return "repair_service"
    return "unknown"


def slug(name):
    return re.sub(r"[^A-Z0-9]+", "_", name.upper()).strip("_")


def load_added():
    """-> (brands, products, fx_extra)  (make_products.py 의 raw 형식)"""
    brands, products = {}, []
    counter = {}
    for f in sorted(ADDED_DIR.glob("*.json")):
        for item in json.loads(f.read_text(encoding="utf-8"))["products"]:
            b, p = item["brand"], item["product"]
            bid = slug(b["name"])
            hist = b.get("history") or {}
            if bid not in brands:
                brands[bid] = {"brand_id": bid, "name": b["name"], "name_ko": b["name_ko"], "origin_country": b["origin_country"],
                               "founded_year": hist.get("founded_year") or 0, "wikidata": "", "official_url": b["official_url"],
                               "note": hist.get("summary", ""),
                               "signature_lines": [x.get("name", "") for x in hist.get("signature_lines", []) if x.get("name")]}
            counter[bid] = counter.get(bid, 0) + 1
            bag = BAG_TYPE.get(p["bag_type"], p["bag_type"])
            rec = {k: p.get(k, "") or "" for k in ("name", "sku", "lining", "dimensions_cm", "strap", "closure", "water_resistance",
                                                   "warranty", "durability_claim", "other_claims", "material", "url")}
            rec.update(product_id=f"{bid[:12]}_{counter[bid]}", brand_id=bid, bag_type=bag, weight_g=p.get("weight_g"),
                       bike_claim="", construction=[], stock=("재고 있음" if str(p.get("stock", "")).startswith("재고 있음") else p.get("stock") or "unknown"),
                       material_class=material_class(p.get("material")), strap_class=strap_class(p["bag_type"], p.get("strap")),
                       closure_class=closure_class(p.get("closure")), water_class=water_class(p.get("water_resistance")),
                       warranty_class=warranty_class(p.get("warranty")))
            for k in ("lining", "dimensions_cm", "strap", "closure", "water_resistance", "warranty"):
                rec[k] = rec[k] or "unknown"
            cur = p["currency"]
            rec["offers"] = [{"market": MARKET.get(cur, cur), "currency": cur, "price": p["price"], "price_type": p.get("price_type") or "판매가",
                              "shipping": "unknown", "tax": "unknown", "seller": f"{b['name']} 공식몰"}]
            products.append(rec)
    return list(brands.values()), products, EXTRA_FX
