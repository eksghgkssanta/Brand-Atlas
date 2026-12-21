"""
제약 조건 위반 0건 테스트 (기획서 10. 평가)
실행: py -3.12 -m pytest tests -q   (또는 py -3.12 tests/test_rank.py)

- 예산 / 소재 / 종류 조건을 어긴 제품이 '추천 후보'에 들어가면 안 된다.
- 정보가 없는 제품은 추천이 아니라 '확인 필요'로 가야 한다.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import rank  # noqa: E402

PRODUCTS = rank.load_products()

CASES = [
    "나는 20대이고 10만 원대 가죽 가방을 찾고 있어. 자전거를 타고 다녀서 내구성이 좋은 제품이면 좋겠어.",
    "30만원 이하 가죽 크로스백",
    "자전거 출퇴근용 백팩 추천",
    "50~70만원 가죽 백팩, 튼튼한 거",
    "20만원대 천연가죽 토트백",
    "100만원 이상 가방",
    "나일론 가방 추천해줘",
    "5만원대 가방",
    "40만원 이하 숄더백",
    "여행용 크로스백 추천, 30만원 이하",
    "천연가죽 메신저백 자전거",
    "10만원대 백팩",
]


def violations(cond, r):
    p, out = r["product"], []
    prices = [o["total_krw"] for o in p["offers"]]
    if (cond["budget_min"] or cond["budget_max"]) and not prices:
        out.append("가격 없음")
    if prices:
        low = min(prices)
        if cond["budget_max"] and low > cond["budget_max"]:
            out.append(f"예산 초과 {low}")
        if cond["budget_min"] and low < cond["budget_min"] * 0.7:          # 예산보다 크게 싼 것도 의도와 다름
            out.append(f"예산 크게 미만 {low}")
    if cond["material"] == "genuine_leather" and p["material_class"] != "genuine_leather":
        out.append("천연가죽 아님")
    if cond["material"] == "any_leather" and p["material_class"] not in ("genuine_leather", "faux_leather"):
        out.append("가죽 아님")
    if cond["material"] == "synthetic_textile" and p["material_class"] != "synthetic_textile":
        out.append("나일론·캔버스 아님")
    # 종류: 같은 종류이거나, '크로스백' 요청이면 크로스 스트랩이 있는 제품까지 허용 (멀티웨이 포셰트·토트)
    crossbody_ok = cond["bag_type"] == "크로스백" and p["strap_class"] in ("crossbody_adjustable", "messenger_adjustable")
    if cond["bag_type"] and cond["bag_type"].replace("백", "") not in p["bag_type"] and not crossbody_ok:
        out.append(f"종류 다름 {p['bag_type']}")
    return out


def test_no_constraint_violation():
    total = 0
    for q in CASES:
        res = rank.recommend(q, PRODUCTS)
        for r in res["ranked"]:
            v = violations(res["conditions"], r)
            assert not v, f"{q} -> {r['product']['product_id']} 위반: {v}"
            total += 1
    print(f"{len(CASES)}개 질문, 추천 후보 {total}개, 제약 위반 0건")


def test_core_question():
    res = rank.recommend(CASES[0], PRODUCTS)
    assert res["ranked"] and res["ranked"][0]["product"]["product_id"] == "HZ_CP14"
    assert any(r["product"]["product_id"] == "RK_LOLO_CROSS" for r in res["needs_check"])
    assert res["clarify"]


def test_score_ignores_brand_fame():
    """같은 스펙이면 브랜드 이름만 바꿔도 점수가 같아야 한다 (유명세 미반영)"""
    p = dict(PRODUCTS[0])
    cond = rank.parse_conditions("가죽 가방")
    a = rank.score_product(p, cond)["score"]
    p["brand"] = "Unknown Brand"
    assert rank.score_product(p, cond)["score"] == a


def test_budget_parser():
    assert rank.parse_budget("10만 원대") == (100000, 199999)
    assert rank.parse_budget("30만원 이하")[1] == 300000
    assert rank.parse_budget("50~70만원") == (500000, 700000)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("통과:", name)


def test_excluded_country_and_brand_never_recommended():
    """'일본 가방 제외', '롱샴 말고' 처럼 빼 달라고 한 나라·브랜드는 후보에 들어가면 안 된다."""
    r = rank.recommend("일본 가방 제외하고 30만원 이하 가죽 가방", PRODUCTS)
    assert r["ranked"] and all(x["product"]["origin_country"] != "일본" for x in r["ranked"] + r["needs_check"])
    assert any("요청에 따라 제외" in e["reason"] for e in r["excluded"])
    r = rank.recommend("롱샴 말고 나일론 가방 추천해줘", PRODUCTS)
    assert all(x["product"]["brand_ko"] != "롱샴" for x in r["ranked"] + r["needs_check"])
    r = rank.recommend("일본 가방 추천해줘", PRODUCTS)      # 제외 표현이 없으면 아무것도 빼지 않는다
    assert any(x["product"]["origin_country"] == "일본" for x in r["ranked"])


def test_include_country_only():
    """'일본 가방만 보여줘' 는 일본 브랜드 제품만 후보에 둔다."""
    for q in ["일본 가방만 보여줘", "일본 가방 추천해줘", "헤르츠 위주로 가죽 가방"]:
        r = rank.recommend(q, PRODUCTS)
        assert r["ranked"] and all(x["product"]["origin_country"] == "일본" for x in r["ranked"] + r["needs_check"]), q
    r = rank.recommend("일본 빼고 가방 추천", PRODUCTS)
    assert all(x["product"]["origin_country"] != "일본" for x in r["ranked"])


def test_include_country_with_bag_type_word():
    """'독일 백팩 추천해줘' 에서 '백팩' 이 '백'+'팩' 으로 잘리지 않고 독일 한정이 적용된다."""
    r = rank.recommend("독일 백팩 추천해줘", PRODUCTS)
    assert r["ranked"] and all(x["product"]["origin_country"] == "독일" and "백팩" in x["product"]["bag_type"] for x in r["ranked"])
