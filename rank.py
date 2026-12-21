"""
상품 추천 순위 계산 (기획서 09. 개인 맞춤 추천 알고리즘)

  1) 질문 구조화      parse_conditions()   "10만 원대 가죽 가방, 자전거 통근, 튼튼한" -> 조건 dict
  2) 필수 조건 적용    hard_filter()         예산·소재·종류를 숫자/범주로 거름 (벡터 유사도 X)
  3) 후보 점수 계산    score_product()       증거 기반 0~5점 x 고정 가중치, 미확인 항목은 0점 + 따로 표시
  4) 근거 확보율       coverage              확인된 지표의 가중치 합

원칙: 광고비·판매 수수료·브랜드 유명세(조회수 등)는 점수에 넣지 않는다. LLM 은 이 순위를 바꾸지 않는다.
"""

import csv
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"

# 고정 가중치 (기획서 초기 제안값)
WEIGHTS = {"durability": 0.35, "use_fit": 0.30, "price_fit": 0.15, "material_care": 0.10, "warranty": 0.10}
LABELS = {"durability": "내구성", "use_fit": "사용 목적 적합성", "price_fit": "가격 적합성",
          "material_care": "소재·관리", "warranty": "보증·수선"}

MATERIAL_WORDS = {"genuine_leather": ["천연가죽", "소가죽", "가죽", "레더", "leather"],
                  "synthetic_textile": ["나일론", "캔버스", "폴리", "nylon", "canvas"]}
BAG_TYPE_WORDS = {"크로스백": ["크로스"], "백팩": ["백팩", "배낭", "리ュック"], "토트백": ["토트"],
                  "숄더백": ["숄더"], "메신저백": ["메신저"]}
USE_CASES = {"cycling": ["자전거", "바이크", "따릉이", "라이딩"], "commute": ["통근", "출퇴근", "통학", "출근"],
             "travel": ["여행"]}


# ---------------------------------------------------------------- 데이터
def load_products():
    def read(name):
        with (DATA / name).open(encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))
    offers = {}
    for o in read("offers.csv"):
        o["total_krw"] = int(float(o["total_krw"]))
        offers.setdefault(o["product_id"], []).append(o)
    products = read("products.csv")
    origin, name_ko = {}, {}
    with (DATA / "brands_atlas.jsonl").open(encoding="utf-8") as f:
        for line in f:
            b = json.loads(line)
            origin[b["brand_id"]] = b["origin_country"]
            name_ko[b["brand_id"]] = b["name_ko"]
    for p in products:
        p["origin_country"] = origin.get(p["brand_id"], "")
        p["brand_ko"] = name_ko.get(p["brand_id"], "")
        p["offers"] = offers.get(p["product_id"], [])
        p["weight_g"] = int(p["weight_g"]) if p["weight_g"] else None
        p["construction"] = [c for c in p["construction"].split(" | ") if c]
    return products


# ---------------------------------------------------------------- 1) 질문 구조화
def parse_budget(q):
    """'10만 원대' -> (100000, 199999), '30만원 이하' -> (0, 300000), '20~30만원' -> (200000, 300000)"""
    q = q.replace(",", "").replace(" ", "")
    m = re.search(r"(\d+)(?:만)?(?:원)?[~-](\d+)만원?", q)
    if m:
        return int(m.group(1)) * 10000, int(m.group(2)) * 10000
    m = re.search(r"(\d+)만원?대", q)
    if m:
        n = int(m.group(1))
        step = 10 ** (len(str(n)) - 1) if n >= 10 else 1                # 10만원대 -> 10만 단위, 5만원대 -> 1만 단위
        return n * 10000, (n + step) * 10000 - 1
    m = re.search(r"(\d+)만원?(?:이하|아래|미만|까지|안쪽|내)", q)
    if m:
        return 0, int(m.group(1)) * 10000
    m = re.search(r"(\d+)만원?(?:이상|넘는)", q)
    if m:
        return int(m.group(1)) * 10000, None
    return None, None


COUNTRY_WORDS = {"프랑스": ["프랑스"], "이탈리아": ["이탈리아"], "영국": ["영국"], "스페인": ["스페인"], "독일": ["독일"],
                 "미국": ["미국"], "일본": ["일본"], "대한민국": ["대한민국", "한국", "국산", "국내"]}
BRAND_WORDS = {"롱샴": "롱샴", "longchamp": "롱샴", "루이까또즈": "루이까또즈", "루이 까또즈": "루이까또즈",
               "헤르츠": "헤르츠", "herz": "헤르츠", "분크": "분크", "vunque": "분크", "로사케이": "로사케이"}


def _load_brand_words():
    """제품이 등록된 브랜드의 한글·영문 이름을 모두 사전에 넣는다 (brands_atlas.jsonl)"""
    try:
        with (DATA / "brands_atlas.jsonl").open(encoding="utf-8") as f:
            for line in f:
                b = json.loads(line)
                ko = b["name_ko"]
                BRAND_WORDS.setdefault(ko.lower(), ko)
                BRAND_WORDS.setdefault(b["name"].lower(), ko)
    except OSError:
        pass


_load_brand_words()
NEGATE = r"[^,.?!\n]{0,8}?(?:제외|빼고|빼줘|빼 줘|말고|아닌|없이|싫어|안\s*(?:볼|쓸|살))"


def parse_exclusions(q):
    """'일본 가방 제외하고', '롱샴 말고' -> 빼야 할 나라·브랜드 (질문에 직접 적힌 것만)"""
    ql = q.lower()
    countries = [c for c, ws in COUNTRY_WORDS.items() if any(re.search(re.escape(w) + NEGATE, ql) for w in ws)]
    brands = sorted({v for k, v in BRAND_WORDS.items() if re.search(re.escape(k) + NEGATE, ql)})
    return countries, brands


ONLY = r"(?:만|위주|중에서|중에|안에서|으로|로|만큼은)"
BAGN = r"(?:가방|백팩|토트백|크로스백|숄더백|메신저백|백|제품)"
ASK = r"\s*" + BAGN + r"\s*(?:추천|보여|찾|알려|있어)"


def parse_inclusions(q, ex_countries, ex_brands):
    """'일본 가방만 보여줘', '헤르츠 위주로', '일본 가방 추천' -> 그 나라·브랜드 제품만 (제외로 말한 것은 뺀다)"""
    ql = q.lower()
    def hit(w):
        return re.search(re.escape(w) + r"\s*" + BAGN + r"?[^,.?!\n]{0,4}?" + ONLY, ql) or re.search(re.escape(w) + ASK, ql) or \
            re.search(re.escape(w) + r"\s*" + BAGN + r"\s*(?:$|[,.?!])", ql)
    countries = [c for c, ws in COUNTRY_WORDS.items() if c not in ex_countries and any(hit(w) for w in ws)]
    brands = sorted({v for k, v in BRAND_WORDS.items() if v not in ex_brands and hit(k)})
    return countries, brands


def parse_conditions(q):
    ql = q.lower()
    bmin, bmax = parse_budget(q)
    material = next((k for k, ws in MATERIAL_WORDS.items() if any(w in ql for w in ws)), None)
    if material == "genuine_leather" and re.search(r"인조|합성|비건", q):
        material = "any_leather"
    use = [k for k, ws in USE_CASES.items() if any(w in q for w in ws)]
    priority = []
    if re.search(r"튼튼|내구|오래|견고", q):
        priority.append("durability")
    if re.search(r"안정|흔들|고정", q) or "cycling" in use:
        priority.append("wearing_stability")
    age = re.search(r"(\d0)대", q)
    ex_countries, ex_brands = parse_exclusions(q)
    in_countries, in_brands = parse_inclusions(q, ex_countries, ex_brands)
    return {
        "exclude_country": ex_countries, "exclude_brand": ex_brands,
        "include_country": in_countries, "include_brand": in_brands,
        "category": "bag",
        "budget_min": bmin, "budget_max": bmax,
        "material": material,
        "bag_type": next((k for k, ws in BAG_TYPE_WORDS.items() if any(w in q for w in ws)), None),
        "use_case": use[0] if use else None,
        "priority": priority,
        "age_group": f"{age.group(1)}s" if age else None,   # 참고 정보일 뿐, 점수에 쓰지 않음
    }


# ---------------------------------------------------------------- 2) 필수 조건
def best_offer(p, cond):
    """예산 비교에 쓸 가격: 원화 환산 최저가 (배송비·관세 미포함)"""
    return min(p["offers"], key=lambda o: o["total_krw"]) if p["offers"] else None


def hard_filter(products, cond):
    """-> (통과, 제외[(상품, 사유)], 확인필요[(상품, 사유)])
    확인필요 = 조건을 어긴 게 아니라 '자료가 없어서' 판단할 수 없는 상품 (실패와 구분해서 보여 준다)"""
    passed, excluded, unknown = [], [], []
    for p in products:
        reasons, missing = [], []
        if p.get("origin_country") in cond.get("exclude_country", []):
            reasons.append(f"요청에 따라 제외 ({p['origin_country']} 브랜드)")
        if p.get("brand") in cond.get("exclude_brand", []) or p.get("brand_ko") in cond.get("exclude_brand", []):
            reasons.append(f"요청에 따라 제외 ({p['brand']})")
        if cond.get("include_country") and p.get("origin_country") not in cond["include_country"]:
            reasons.append(f"요청한 나라 아님 ({p['origin_country']} 브랜드)")
        if cond.get("include_brand") and p.get("brand_ko") not in cond["include_brand"]:
            reasons.append(f"요청한 브랜드 아님 ({p['brand']})")
        offer = best_offer(p, cond)
        if cond["budget_min"] is not None or cond["budget_max"] is not None:
            if not offer:
                missing.append("가격 미확인")
            else:
                price = offer["total_krw"]
                if cond["budget_max"] is not None and price > cond["budget_max"]:
                    reasons.append(f"예산 초과 ({price:,}원)")
                if cond["budget_min"] is not None and price < cond["budget_min"] * 0.7:
                    reasons.append(f"예산보다 크게 저렴 ({price:,}원)")
        if cond["material"] == "genuine_leather":
            if p["material_class"] == "unknown":
                missing.append("소재 미확인")
            elif p["material_class"] != "genuine_leather":
                reasons.append(f"천연가죽 아님 ({p['material']})")
        elif cond["material"] == "any_leather":
            if p["material_class"] == "unknown":
                missing.append("소재 미확인")
            elif p["material_class"] not in ("genuine_leather", "faux_leather"):
                reasons.append(f"가죽 아님 ({p['material']})")
        elif cond["material"] == "synthetic_textile":
            if p["material_class"] == "unknown":
                missing.append("소재 미확인")
            elif p["material_class"] != "synthetic_textile":
                reasons.append(f"원단 소재 아님 ({p['material']})")
        if cond["bag_type"] and cond["bag_type"].replace("백", "") not in p["bag_type"]:
            # 크로스백 요청인데 크로스 스트랩이 있는 토트·포셰트는 통과
            if not (cond["bag_type"] == "크로스백" and p["strap_class"] in ("crossbody_adjustable", "messenger_adjustable")):
                reasons.append(f"종류 다름 ({p['bag_type']})")
        if reasons:
            excluded.append((p, " / ".join(reasons)))
        elif missing:
            unknown.append((p, " / ".join(missing)))
        else:
            passed.append(p)
    return passed, excluded, unknown


# ---------------------------------------------------------------- 3) 점수 (0~5, None = 미확인)
def s_durability(p):
    if p["material_class"] == "unknown" and not p["construction"] and not p["durability_claim"]:
        return None, "소재·구조 정보 없음"
    s = {"genuine_leather": 2, "synthetic_textile": 2, "faux_leather": 1}.get(p["material_class"], 0)
    s += min(2, len(p["construction"]))
    s += 1 if p["durability_claim"] and "연약" not in p["durability_claim"] else 0
    why = f"소재 {p['material']}, 구조 표기 {len(p['construction'])}건" + (", 내구성 문구 있음" if p["durability_claim"] else "")
    return min(5, s), why


STRAP_BASE = {"backpack_padded": 4, "messenger_adjustable": 4, "crossbody_adjustable": 3,
              "shoulder_adjustable": 2, "chain": 1, "handles_only": 0}
STRAP_KO = {"backpack_padded": "쿠션 백팩 스트랩", "messenger_adjustable": "조절식 메신저 스트랩",
            "crossbody_adjustable": "조절식 크로스 스트랩", "shoulder_adjustable": "숄더 스트랩",
            "chain": "체인 스트랩", "handles_only": "손잡이만"}


def s_use_fit(p, cond):
    """사용 목적 적합성. 자전거 = 몸에 고정되는 착용 방식 + 닫히는 여밈 + 제조사의 자전거 언급"""
    if p["strap_class"] == "unknown":
        return None, "착용 방식 정보 없음"
    s = STRAP_BASE.get(p["strap_class"], 1)
    why = [STRAP_KO.get(p["strap_class"], p["strap_class"])]
    if p["closure_class"] in ("zipper", "flap_hook"):
        s += 1
        why.append("닫히는 여밈(" + p["closure"] + ")")
    elif p["closure_class"] == "magnetic":
        why.append("자석 여밈(완전히 닫히지 않음)")
    if cond["use_case"] == "cycling":
        if p["bike_claim"]:
            s += 1
            why.append("제조사가 자전거 사용 언급")
        if p["weight_g"] and p["weight_g"] >= 1500:
            s -= 1
            why.append(f"무거움({p['weight_g']}g)")
    return max(0, min(5, s)), ", ".join(why)


def s_price(p, cond):
    offer = best_offer(p, cond)
    if not offer:
        return None, "가격 미확인"
    price, lo, hi = offer["total_krw"], cond["budget_min"], cond["budget_max"]
    if lo is None and hi is None:
        return 3, f"{price:,}원 (예산 조건 없음)"
    if (hi is None or price <= hi) and (lo is None or price >= lo):
        return 5, f"{price:,}원, 예산 안"
    if hi is not None and price > hi:
        over = price / hi - 1
        return (2 if over <= 0.2 else 0), f"{price:,}원, 예산 {over:.0%} 초과"
    return 4, f"{price:,}원, 예산보다 저렴"


def s_material(p, cond):
    if p["material_class"] == "unknown":
        return None, "소재 미확인"
    s = 3 if (cond["material"] in (None, p["material_class"]) or
              (cond["material"] == "any_leather" and "leather" in p["material_class"])) else 1
    if p["water_class"] in ("agent_applicable", "claimed"):
        s += 1
    elif p["water_class"] == "warns_rain":
        s -= 1
    return max(0, min(5, s)), f"{p['material']}, 방수 {p['water_resistance'] if p['water_class'] != 'unknown' else '미확인'}"


def s_warranty(p):
    table = {"repair_service": (5, "공식 수선 서비스"), "lifetime": (5, "평생 보증(제조사 표기)"), "3y": (5, "보증 3년"),
             "2y": (4, "보증 2년"), "1y": (4, "A/S 1년"), "6m": (3, "A/S 6개월")}
    return table.get(p["warranty_class"], (None, "보증·수선 미확인"))


def score_product(p, cond):
    parts = {
        "durability": s_durability(p),
        "use_fit": s_use_fit(p, cond),
        "price_fit": s_price(p, cond),
        "material_care": s_material(p, cond),
        "warranty": s_warranty(p),
    }
    total = sum(WEIGHTS[k] * (s or 0) / 5 for k, (s, _) in parts.items()) * 100
    coverage = sum(WEIGHTS[k] for k, (s, _) in parts.items() if s is not None)
    return {"score": round(total), "coverage": round(coverage * 100),
            "parts": {k: {"label": LABELS[k], "score": s, "why": why, "weight": WEIGHTS[k]} for k, (s, why) in parts.items()},
            "unknown": [LABELS[k] for k, (s, _) in parts.items() if s is None]}


def recommend(question, products=None, cond=None):
    products = products or load_products()
    cond = cond or parse_conditions(question)
    passed, excluded, unknown = hard_filter(products, cond)
    ranked = sorted(({"product": p, **score_product(p, cond)} for p in passed), key=lambda r: (-r["score"], -r["coverage"]))
    needs_check = [{"product": p, "reason": r, **score_product(p, cond)} for p, r in unknown]
    # 대안: 후보가 2개 미만이면 예산을 50% 늘렸을 때 들어오는 제품 (조건 완화 시 무엇이 가능한지 보여 줌)
    alternatives = []
    if len(ranked) < 2 and cond["budget_max"]:
        relaxed = {**cond, "budget_max": int(cond["budget_max"] * 1.5)}
        got, _, _ = hard_filter(products, relaxed)
        have = {r["product"]["product_id"] for r in ranked}
        alternatives = sorted(({"product": p, "relaxed": f"예산 {round(relaxed['budget_max'] / 10000)}만 원까지", **score_product(p, relaxed)}
                               for p in got if p["product_id"] not in have), key=lambda r: -r["score"])[:3]
    return {"conditions": cond, "ranked": ranked, "needs_check": needs_check, "alternatives": alternatives,
            "excluded": [{"product": p, "reason": r} for p, r in excluded],
            "clarify": clarifying_questions(cond, ranked)}


def describe_conditions(cond):
    parts = []
    if cond["budget_min"] or cond["budget_max"]:
        lo = f"{cond['budget_min']:,}" if cond["budget_min"] else "0"
        hi = f"{cond['budget_max']:,}" if cond["budget_max"] else "제한 없음"
        parts.append(f"예산 {lo}~{hi}원")
    if cond.get("include_country") or cond.get("include_brand"):
        parts.append("한정 " + ", ".join(cond.get("include_country", []) + cond.get("include_brand", [])))
    if cond.get("exclude_country") or cond.get("exclude_brand"):
        parts.append("제외 " + ", ".join(cond.get("exclude_country", []) + cond.get("exclude_brand", [])))
    names = {"genuine_leather": "천연가죽", "any_leather": "가죽(인조 포함)", "synthetic_textile": "나일론·캔버스"}
    if cond["material"]:
        parts.append(f"소재 {names[cond['material']]}")
    if cond["bag_type"]:
        parts.append(f"종류 {cond['bag_type']}")
    if cond["use_case"]:
        parts.append({"cycling": "용도 자전거", "commute": "용도 통근", "travel": "용도 여행"}[cond["use_case"]])
    if cond["priority"]:
        parts.append("우선순위 " + ", ".join({"durability": "내구성", "wearing_stability": "착용 안정성"}[p] for p in cond["priority"]))
    return " / ".join(parts) or "조건 없음"


def result_table(res):
    """LLM 에 넘기는 계산 결과 (순위·점수·미확인 항목·가격 기준일)"""
    def offer_text(p):
        o = min(p["offers"], key=lambda o: o["total_krw"]) if p["offers"] else None
        return (f"{int(float(o['price'])):,} {o['currency']} ≈ {o['total_krw']:,}원 ({o['market_country']} {o['seller']}, {o['price_type']}, "
                f"{o['observed_at']} 기준, {o['note']})") if o else "가격 미확인"
    def block(r, tag):
        p = r["product"]
        parts = "; ".join(f"{v['label']} {v['score'] if v['score'] is not None else '미확인'}/5 ({v['why']})"
                          for v in r["parts"].values())
        return (f"- {tag} {p['brand']} {p['name']} [{p['product_id']}] 적합도 {r['score']}점 / 근거 확보율 {r['coverage']}%\n"
                f"  가격: {offer_text(p)}\n  항목: {parts}\n  미확인: {', '.join(r['unknown']) or '없음'}")
    lines = [f"해석한 조건: {describe_conditions(res['conditions'])}"]
    lines += [block(r, f"{i}순위") for i, r in enumerate(res["ranked"][:3], 1)] or ["- 조건을 모두 만족하는 제품 없음"]
    lines += [block(r, f"확인 필요({r['reason']})") for r in res["needs_check"][:2]]
    lines += [block(r, f"대안({r['relaxed']})") for r in res["alternatives"]]
    if res["excluded"]:
        lines.append("제외: " + "; ".join(f"{e['product']['brand']} {e['product']['name']} - {e['reason']}" for e in res["excluded"][:8]))
    if res["clarify"]:
        lines.append("추가 확인 질문: " + " / ".join(res["clarify"]))
    return "\n".join(lines)


def clarifying_questions(cond, ranked):
    """기획서: 조건이 불명확하거나 후보가 없으면 확인·완화 질문을 제시"""
    qs = []
    if cond["material"] == "genuine_leather":
        qs.append("천연가죽만 원하시나요, 인조가죽도 괜찮으신가요?")
    if cond["budget_max"]:
        qs.append("예산은 해외 배송비·관세를 포함한 금액인가요?")
    if cond["use_case"] == "cycling":
        qs.append("노트북도 넣으시나요? 비 오는 날에도 자전거를 타시나요?")
    if not ranked and cond["budget_max"]:
        qs.insert(0, f"조건에 맞는 제품이 없습니다. 예산을 {cond['budget_max'] // 10000 + 10}만 원까지 늘려 볼까요?")
    return qs


if __name__ == "__main__":
    out = recommend("나는 20대이고 10만 원대 가죽 가방을 찾고 있어. 자전거를 타고 다녀서 내구성이 좋은 제품이면 좋겠어.")
    print(out["conditions"])
    for r in out["ranked"]:
        print("추천", r["product"]["product_id"], r["score"], f"근거 {r['coverage']}%", r["unknown"])
    for r in out["needs_check"]:
        print("확인필요", r["product"]["product_id"], r["reason"])
    for r in out["excluded"]:
        print("제외", r["product"]["product_id"], r["reason"])
    print(out["clarify"])
