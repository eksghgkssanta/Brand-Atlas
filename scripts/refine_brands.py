"""
2단계: 브랜드 목록 정리 + 한국어 위키백과 보충

  입력:  data/brands.json  (fetch_brands.py 결과)
  출력:  data/brands_clean.csv, data/brands_clean.json

  A) 잡음 정리 (영어 목록)
     - 삭제: 영화, TV, 다큐멘터리, '~목록' 문서, 시계 모델
     - 표시: 디자이너 인물 문서는 doc_type='인물'로 남긴다
             (예: 크리스찬 루부탱 - 사람 이름이 곧 브랜드 이름이라 브랜드 역사가 문서에 들어 있음)
  B) 한국어 위키백과 보충
     - 패션 전용 분류(예: 프랑스의 패션 브랜드, 대한민국의 의류 기업)는 그대로 추가
     - 일반 분류(예: 프랑스의 브랜드)는 첫 문단에 패션 관련 단어가 있을 때만 추가
       (예: 루이까또즈 - 영어 위키백과에 없고 위키데이터 속성도 비어 있음)
     - 이미 영어 목록에 있는 브랜드(같은 한국어 문서)는 중복으로 보고 건너뛴다

실행:  py -3.12 scripts/refine_brands.py
"""

import csv
import json
import re
import time
from pathlib import Path

from fetch_brands import COUNTRIES, api_get, api_query_all, claim_year, wikidata_entities

DATA = Path(__file__).resolve().parent.parent / "data"
KO_HOST = "ko.wikipedia.org"

# ---------------------------------------------------------------- A) 잡음 기준
DROP_CAT = re.compile(r"\bfilms?\b|television|documentar|video games|novels|albums|songs|Watch models", re.I)
PERSON_CAT = re.compile(r"\bbirths\b|\bdeaths\b|living people", re.I)

# ---------------------------------------------------------------- B) 한국어 분류
# 국가 키 -> 한국어 국가명
KO_NAME = {k: v[1] for k, v in COUNTRIES.items()}
FASHION_CATS = ["{}의 패션 브랜드", "{}의 의류 기업", "{}의 의류 브랜드"]   # 바로 추가
GENERAL_CATS = ["{}의 브랜드"]                                                # 첫 문단 검사 후 추가
# 명품/럭셔리/고급/액세서리는 자동차·전자제품 설명에도 나와서 판단 단어에서 뺐다
FASHION_WORDS = re.compile(r"패션|의류|가방|핸드백|잡화|신발|구두|스니커즈|운동화|아웃도어|스포츠웨어|캐주얼|의복")

TAG_RULES = [   # 첫 문단 단어 -> 태그
    (r"가방|핸드백|백팩|가죽 ?제품|잡화", "가방"),
    (r"신발|구두|스니커즈|운동화|부츠", "신발"),
    (r"아웃도어|등산", "아웃도어"),
    (r"명품|럭셔리|고급", "럭셔리"),
    (r"스포츠", "스포츠"),
    (r"의류|패션|캐주얼|옷", "의류"),
]
NOT_BRAND_KO = re.compile(r"영화|드라마|출생|사망|텔레비전 프로그램|목록|자동차|음료|생수|전자|반도체|식품|호텔|항공")


def ko_category_pages(cat):
    titles, cont = [], {}
    while True:
        d = api_get(KO_HOST, {"action": "query", "list": "categorymembers", "cmtitle": f"분류:{cat}",
                              "cmtype": "page", "cmlimit": "max", **cont})
        titles += [m["title"] for m in d.get("query", {}).get("categorymembers", [])]
        if "continue" not in d:
            return titles
        cont = d["continue"]


def ko_details(titles):
    """첫 문단 텍스트, 분류, 위키데이터 ID (첫 문단 추출은 한 번에 20개까지). 캐시에 저장."""
    cache = DATA / "cache_ko.json"
    out = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    titles = sorted(set(titles) - set(out))
    for i in range(0, len(titles), 20):
        res = api_query_all(KO_HOST, {
            "titles": "|".join(titles[i:i + 20]),
            "prop": "extracts|categories|pageprops", "exintro": 1, "explaintext": 1, "exlimit": 20,
            "clshow": "!hidden", "cllimit": "max", "ppprop": "wikibase_item",
        })
        out.update(res)
        cache.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
        print(f"  한국어 문서 {min(i + 20, len(titles))}/{len(titles)}")
        time.sleep(0.5)
    return out


def main():
    rows = json.loads((DATA / "brands.json").read_text(encoding="utf-8"))

    # ------------------------------------------------ A) 잡음 정리
    kept, dropped, persons = [], 0, 0
    for r in rows:
        cats = r["categories"]
        if r["name_en"].startswith("List of") or DROP_CAT.search(cats) or DROP_CAT.search(r["name_en"]):
            dropped += 1
            continue
        r["doc_type"] = "인물" if PERSON_CAT.search(cats) else "브랜드"
        persons += r["doc_type"] == "인물"
        r["source"] = "enwiki"
        kept.append(r)
    print(f"A) 잡음 삭제 {dropped}개, 인물 문서 표시 {persons}개, 남은 {len(kept)}개")

    # ------------------------------------------------ B) 한국어 보충
    have_ko = {r["kowiki"] for r in kept if r["kowiki"]}
    have_qid = {r["wikidata"] for r in kept if r["wikidata"]}
    cand = {}   # 한국어 제목 -> {"country": 국가키, "direct": 패션 분류 출신인지}
    for key, ko in KO_NAME.items():
        for pat, direct in [(p, True) for p in FASHION_CATS] + [(p, False) for p in GENERAL_CATS]:
            cat = pat.format(ko)
            try:
                pages = ko_category_pages(cat)
            except Exception as e:
                print(f"  !! {cat} 실패({e})")
                continue
            if pages:
                print(f"[분류] {cat}: {len(pages)}개")
            for t in pages:
                c = cand.setdefault(t, {"country": key, "direct": False})
                c["direct"] = c["direct"] or direct
            time.sleep(0.3)
    cand = {t: v for t, v in cand.items() if t not in have_ko}
    print(f"B) 한국어 후보 {len(cand)}개 (영어 목록과 겹치는 문서 제외)")

    det = ko_details(cand.keys())
    new_qids = [d.get("pageprops", {}).get("wikibase_item") for d in det.values()]
    ents = wikidata_entities([q for q in new_qids if q])   # 캐시가 있으면 새로 받는 것만

    added = []
    for t, d in det.items():
        if d.get("missing") or t not in cand or ":" in t.split(" ")[0]:   # '사용자:' 같은 비문서 제외
            continue
        intro = (d.get("extract") or "").strip()
        cats = [c["title"].removeprefix("분류:") for c in d.get("categories", [])]
        qid = d.get("pageprops", {}).get("wikibase_item", "")
        if qid and qid in have_qid:
            continue                                    # 같은 위키데이터 항목 = 이미 있는 브랜드
        if NOT_BRAND_KO.search(" ".join(cats)):
            continue
        if not cand[t]["direct"] and not FASHION_WORDS.search(intro[:400]):
            continue                                    # 일반 분류인데 패션 브랜드가 아님
        tags = {tag for pat, tag in TAG_RULES if re.search(pat, intro[:400])} or {"의류"}
        key = cand[t]["country"]
        added.append({
            "name_en": "", "name_ko": t, "country": key, "country_ko": KO_NAME[key],
            "all_countries": key, "founded": claim_year(ents.get(qid, {}), "P571") or "",
            "tags": "|".join(sorted(tags)), "wikidata": qid, "enwiki": "", "kowiki": t,
            "categories": "|".join(cats), "doc_type": "브랜드", "source": "kowiki",
        })
    print(f"   한국어 위키백과에서 {len(added)}개 추가")

    out = kept + added
    out.sort(key=lambda r: (r["country"], r["name_en"] or r["name_ko"]))
    with open(DATA / "brands_clean.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    (DATA / "brands_clean.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n완료: {len(out)}개 -> {DATA / 'brands_clean.csv'}")
    for ko in KO_NAME.values():
        sub = [r for r in out if r["country_ko"] == ko]
        print(f"  {ko}: {len(sub)}개 (한국어 문서 {sum(1 for r in sub if r['kowiki'])}개)")


if __name__ == "__main__":
    main()
