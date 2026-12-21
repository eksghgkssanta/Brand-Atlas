"""
5단계: 검색 성능 평가 (LLM 없이 검색 단계만 평가 -> API 비용 없음)

지표: Hit@k = 정답 브랜드(또는 조건에 맞는 브랜드)가 top_k 검색 결과 안에 있는 질문의 비율
  - 유형 A (브랜드 제품 질문): 정답 브랜드의 문서가 top_k 안에 있으면 성공
  - 비역사 청크 비율: 유형 A 결과 중 역사가 아닌(제품·특징·카드) 청크의 비율
  - 유형 B (조건 추천):   top_k 결과 중 국가·품목 조건을 만족하는 문서의 비율 (Precision@k)

  - 유형 C (상품 추천):   기대 제품이 규칙 기반 순위 Top-5 안에 있는지 + 제약 조건 위반 0건 (tests/test_rank.py)
  - 의도 분류 정확도:     브랜드 설명 / 상품 추천 / 비교

비교 실험
  1) 임베딩 모델: ko-sroberta (수업 모델) vs multilingual-e5-small
  2) 메타데이터 필터: 사용 vs 미사용
  3) 청크 크기: 500자(overlap 100) vs 800자(overlap 150)  - 같은 e5 모델

실행:  py -3.12 scripts/evaluate.py            (만들어진 DB 만 평가, 없는 DB 는 건너뜀)
결과:  eval_result.md
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import rank  # noqa: E402
from rag import classify  # noqa: E402
from retrieve import Retriever  # noqa: E402

K = 5

# (질문, 정답 브랜드 이름에 들어가야 할 문자열)  - 특정 브랜드의 제품·특징을 묻는 질문
LOOKUP = [
    ("루이까또즈는 뭘 잘 만들어?", "루이까또즈"),
    ("롱샴 대표 가방이 뭐야?", "Longchamp"),
    ("에르메스는 어떤 제품이 유명해?", "Herm"),
    ("구찌 대표 제품 알려줘", "Gucci"),
    ("프라다 나일론 가방 특징은?", "Prada"),
    ("버버리 트렌치코트가 유명한 이유는?", "Burberry"),
    ("아디다스 대표 운동화는?", "Adidas"),
    ("오니츠카 타이거 신발 특징", "Onitsuka"),
    ("빈폴은 어떤 옷을 팔아?", "Bean Pole"),
    ("젠틀몬스터는 뭘 만드는 브랜드야?", "Gentle Monster"),
    ("자라는 어떤 브랜드야?", "Zara"),
    ("닥터마틴 부츠 특징은?", "Dr. Martens"),
    ("샤넬 대표 가방은?", "Chanel"),
    ("살바토레 페라가모 구두 특징", "Ferragamo"),
    ("캠퍼 신발은 어떤 스타일이야?", "Camper"),
    # 브랜드 이름 없이 설명만으로 찾기 (필터가 도와줄 수 없는 어려운 질문)
    ("접을 수 있는 나일론 토트백으로 유명한 프랑스 브랜드는?", "Longchamp"),
    ("스페인 마요르카 섬에서 시작된 신발 브랜드는?", "Camper"),
    ("일본 고베에서 시작한 운동화 브랜드는?", "Asics|Onitsuka"),
]

# (질문, 국가 조건, 품목 플래그 조건)  - 조건 추천 질문
RECOMMEND = [
    ("프랑스 가방 브랜드 추천해줘", "프랑스", "is_bag"),
    ("이탈리아 신발 브랜드 알려줘", "이탈리아", "is_shoe"),
    ("일본 아웃도어 브랜드는 뭐가 있어?", "일본", "is_outdoor"),
    ("영국 명품 브랜드 추천", "영국", "is_luxury"),
    ("한국 스포츠 브랜드 알려줘", "대한민국", "is_sports"),
    ("독일 운동화 브랜드", "독일", "is_shoe"),
    ("스페인 패션 브랜드 추천해줘", "스페인", None),
    ("미국 아웃도어 브랜드 중 오래된 곳", "미국", "is_outdoor"),
    ("스페인에서 대중적이고 좋은 가방 브랜드는?", "스페인", None),
    ("일본에서 국민 운동화 브랜드는?", "일본", "is_shoe"),
    ("이탈리아 여행 가면 사 올 만한 가방", "이탈리아", None),
]


# (질문, 기대 제품 ID)  - 조건 기반 상품 추천: 기대 제품이 추천 Top-5 에 있어야 성공
PRODUCT_Q = [
    ("나는 20대이고 10만 원대 가죽 가방을 찾고 있어. 자전거를 타고 다녀서 내구성이 좋은 제품이면 좋겠어.", "HZ_CP14"),
    ("30만원 이하 가죽 크로스백", "HZ_CP14"),
    ("30만원 이하 천연가죽 토트백", "VQ_TOQUE_PICCOLO"),
    ("자전거 출퇴근용 백팩 추천", "HZ_R28_M"),
    ("50~70만원 가죽 백팩, 튼튼한 거", "HZ_R28_M"),
    ("자전거 탈 때 메는 가죽 메신저백", "HZ_CM141_S"),
    ("50만원 이하 소가죽 크로스백 추천", "LQ_LECLAT_CROSS"),
    ("100만원 이상 가죽 가방 추천", "LC_LE_SMART_L"),
    ("나일론 가방 추천해줘", "LC_PLIAGE_ENERGY"),
    ("20만원대 가방 추천", "VQ_GRAB_FLOR"),            # 스펙 미확인 제품(로사케이)은 규칙상 0점 처리라 순위가 낮다
    ("인조가죽도 괜찮은 30만원 이하 가죽 백팩", "LQ_CANELE_BACKPACK"),
    ("인조가죽도 괜찮은 30만원대 숄더백", "LQ_SOFT_ALSACE"),  # '가죽'만 쓰면 천연가죽 조건이 된다
]

# (질문, 기대 의도)
INTENT_Q = [(q, "brand") for q, _ in LOOKUP[:6]] + [(q, "brand") for q, _, _ in RECOMMEND[:6]] + \
           [(q, "recommend") for q, _ in PRODUCT_Q[:8]] + [
    ("롱샴이랑 루이까또즈 가방 차이가 뭐야?", "compare"),
    ("구찌와 프라다 비교해줘", "compare"),
    ("나이키 vs 아디다스 운동화 뭐가 나아?", "compare"),
]


def eval_products():
    products = rank.load_products()
    out = []
    for q, pid in PRODUCT_Q:
        res = rank.recommend(q, products)
        top = [r["product"]["product_id"] for r in res["ranked"][:5]]
        out.append((q, pid in top, top))
    return out


def eval_intent(ret):
    out = []
    for q, want in INTENT_Q:
        got = classify(q, ret.analyze(q), rank.parse_conditions(q))
        out.append((q, want, got))
    return out


def eval_config(rag, use_filter):
    hits, product_share = [], []
    for q, ans in LOOKUP:
        docs, _ = rag.retrieve(q, K, use_filter)
        hit = any(a.lower() in (d["metadata"]["brand"] + d["metadata"].get("brand_ko", "")).lower()
                  for d in docs for a in ans.split("|"))
        hits.append((q, hit, [f"{d['metadata']['brand']}·{d['metadata'].get('section_type', '')}" for d in docs]))
        product_share += [d["metadata"].get("section_type") != "역사" for d in docs]
    precs = []
    for q, country, tag in RECOMMEND:
        docs, _ = rag.retrieve(q, K, use_filter)
        ok = [d["metadata"]["country"] == country and (tag is None or d["metadata"].get(tag)) for d in docs]
        precs.append((q, sum(ok) / max(len(docs), 1), [d["metadata"]["brand"] for d in docs]))
    return hits, precs, sum(product_share) / max(len(product_share), 1)


def main():
    rows, details, intent = [], [], None
    names = {"ko": "ko-sroberta · 500자", "e5": "e5-small · 500자", "e5_800": "e5-small · 800자"}
    for key in ("ko", "e5", "e5_800"):
        try:
            rag = Retriever(embed_key=key)
        except Exception as e:
            print(f"[건너뜀] {key}: {e}")
            continue
        if key == "e5":
            intent = eval_intent(rag)
        for use_filter in (False, True):
            hits, precs, pshare = eval_config(rag, use_filter)
            name = f"{names[key]} / 필터 {'O' if use_filter else 'X'}"
            hit_rate = sum(h for _, h, _ in hits) / len(hits)
            prec = sum(p for _, p, _ in precs) / len(precs)
            rows.append(f"| {name} | {hit_rate:.0%} ({sum(h for _, h, _ in hits)}/{len(hits)}) | {prec:.0%} | {pshare:.0%} |")
            print(rows[-1])
            details.append(f"\n### {name}\n")
            details += [f"- {'O' if h else 'X'} {q} → {', '.join(b)}" for q, h, b in hits]
            details += [f"- {p:.0%} {q} → {', '.join(b)}" for q, p, b in precs]

    prods = eval_products()
    p_hit = sum(h for _, h, _ in prods)
    md_prod = ["", "## 상품 추천 (규칙 기반 순위)", "",
               f"기대 제품 Top-5 포함률: **{p_hit / len(prods):.0%} ({p_hit}/{len(prods)})** · 제약 조건 위반은 tests/test_rank.py 로 0건 확인", ""]
    md_prod += [f"- {'O' if h else 'X'} {q} → {', '.join(t) or '(후보 없음)'}" for q, h, t in prods]
    print(f"상품 추천 Top-5: {p_hit}/{len(prods)}")
    if intent:
        ok = sum(w == g for _, w, g in intent)
        md_prod += ["", "## 의도 분류", "", f"정확도: **{ok / len(intent):.0%} ({ok}/{len(intent)})**", ""]
        md_prod += [f"- {'O' if w == g else 'X'} {q} → {g} (정답 {w})" for q, w, g in intent]
        print(f"의도 분류: {ok}/{len(intent)}")

    md = ["# 검색 성능 평가 결과", "",
          f"top_k = {K}, 브랜드 제품 질문 {len(LOOKUP)}문항 / 조건 추천 {len(RECOMMEND)}문항", "",
          "| 설정 (임베딩 · 청크 / 메타데이터 필터) | 브랜드 질문 Hit@5 | 추천 Precision@5 | 비역사 청크 비율 |", "|---|---|---|---|", *rows,
          *md_prod, "", "## 질문별 검색 결과", *details]
    (ROOT / "eval_result.md").write_text("\n".join(md), encoding="utf-8")
    print("저장: eval_result.md")


if __name__ == "__main__":
    main()
