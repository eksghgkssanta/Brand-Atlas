"""
1단계: 위키백과 분류 + 위키데이터로 '국가별 패션 브랜드 목록'을 만든다.

흐름
  1) 영어 위키백과 분류에서 브랜드 문서 제목을 모은다.
     - 국가별:  Category:Clothing brands of France ...
     - 품목별:  Category:Shoe brands, Bags (fashion), Luxury brands ...
  2) 문서마다 한국어 문서 제목(langlinks), 위키데이터 ID, 분류 목록을 가져온다.
  3) 위키데이터에서 국가(P495 원산지 / P17 국가), 창립연도(P571)를 보충한다.
  4) data/brands.csv, data/brands.json 으로 저장한다.

실행:  py -3.12 scripts/fetch_brands.py
"""

import csv
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# ---------------------------------------------------------------- 설정
# 국가 이름: (위키백과 분류에 쓰이는 표기, 한국어, 위키데이터 ID, 형용사형)
COUNTRIES = {
    "France":         ("France",              "프랑스", "Q142", "French"),
    "Italy":          ("Italy",               "이탈리아", "Q38", "Italian"),
    "South Korea":    ("South Korea",         "대한민국", "Q884", "South Korean"),
    "Japan":          ("Japan",               "일본", "Q17", "Japanese"),
    "United Kingdom": ("the United Kingdom",  "영국", "Q145", "British"),
    "United States":  ("the United States",   "미국", "Q30", "American"),
    "Germany":        ("Germany",             "독일", "Q183", "German"),
    "Spain":          ("Spain",               "스페인", "Q29", "Spanish"),
}

# 품목별 분류 -> 붙일 태그
TOPIC_CATEGORIES = {
    "Shoe brands": "신발",
    "Bags (fashion)": "가방",
    "Luxury brands": "럭셔리",
    "High fashion brands": "하이패션",
    "Outdoor clothing brands": "아웃도어",
}

SUBCAT_DEPTH = 1          # 하위 분류를 몇 단계까지 따라갈지
OUT_DIR = Path(__file__).resolve().parent.parent / "data"
HEADERS = {"User-Agent": "student-rag-homework/0.1 (educational script)"}

# 회사/브랜드임을 보여주는 위키데이터 속성: 창립자, 본사, 업종, 모회사, 소유자, 국가
COMPANY_PROPS = ["P112", "P159", "P452", "P749", "P127", "P17"]


# ---------------------------------------------------------------- 공통 요청
def api_get(host, params, retries=6):
    """MediaWiki API 호출. 429(요청 과다)면 기다렸다가 다시 시도한다."""
    params = {**params, "format": "json", "formatversion": 2}
    if host != "www.wikidata.org":      # 위키데이터는 장애 중 지연이 커서 maxlag를 빼고 천천히 보낸다
        params["maxlag"] = 5
    url = f"https://{host}/w/api.php?" + urllib.parse.urlencode(params)
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.load(r)
            if data.get("error", {}).get("code") == "maxlag":
                raise urllib.error.HTTPError(url, 503, "maxlag", None, None)
            return data
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < retries - 1:
                wait = int((e.headers or {}).get("Retry-After", 0) or 0) or 15 * (attempt + 1)
                print(f"  ...요청 제한({e.code}), {wait}초 대기")
                time.sleep(wait)
                continue
            raise


def api_query_all(host, params):
    """continue 토큰을 따라가며 query 결과의 pages를 제목 기준으로 합친다."""
    merged, cont = {}, {}
    while True:
        data = api_get(host, {"action": "query", **params, **cont})
        for pg in data.get("query", {}).get("pages", []):
            cur = merged.setdefault(pg["title"], {"title": pg["title"]})
            for k, v in pg.items():
                if isinstance(v, list):
                    cur.setdefault(k, []).extend(v)
                elif isinstance(v, dict):
                    cur.setdefault(k, {}).update(v)
                else:
                    cur[k] = v
        if "continue" not in data:
            return merged
        cont = data["continue"]
        time.sleep(0.3)


# ---------------------------------------------------------------- 1) 분류에서 문서 모으기
def category_pages(cat, depth):
    """분류 안의 문서 제목들 (하위 분류는 depth 단계까지)."""
    titles, cont = set(), {}
    subcats = []
    while True:
        data = api_get("en.wikipedia.org", {
            "action": "query", "list": "categorymembers",
            "cmtitle": f"Category:{cat}", "cmtype": "page|subcat",
            "cmlimit": "max", **cont,
        })
        for m in data["query"]["categorymembers"]:
            if m["ns"] == 0:
                titles.add(m["title"])
            elif m["ns"] == 14:
                subcats.append(m["title"].removeprefix("Category:"))
        if "continue" not in data:
            break
        cont = data["continue"]
    if depth > 0:
        for sc in subcats:
            time.sleep(0.3)
            titles |= category_pages(sc, depth - 1)
    return titles


def collect_titles():
    found = {}   # 제목 -> {"countries_from_cat": set, "tags": set}
    for key, (cat_name, *_rest) in COUNTRIES.items():
        cat = f"Clothing brands of {cat_name}"
        pages = category_pages(cat, SUBCAT_DEPTH)
        print(f"[분류] {cat}: {len(pages)}개")
        for t in pages:
            info = found.setdefault(t, {"countries_from_cat": set(), "tags": set()})
            info["countries_from_cat"].add(key)
            info["tags"].add("의류")
    for cat, tag in TOPIC_CATEGORIES.items():
        pages = category_pages(cat, SUBCAT_DEPTH)
        print(f"[분류] {cat}: {len(pages)}개")
        for t in pages:
            info = found.setdefault(t, {"countries_from_cat": set(), "tags": set()})
            info["tags"].add(tag)
    return found


# ---------------------------------------------------------------- 2) 위키백과 문서 정보
def page_details(titles):
    """한국어 문서 제목, 위키데이터 ID, 분류 목록 (50개씩 묶어서)."""
    out = {}
    titles = sorted(titles)
    for i in range(0, len(titles), 50):
        chunk = titles[i:i + 50]
        res = api_query_all("en.wikipedia.org", {
            "titles": "|".join(chunk),
            "prop": "pageprops|langlinks|categories",
            "ppprop": "wikibase_item", "lllang": "ko", "lllimit": "max",
            "clshow": "!hidden", "cllimit": "max",
        })
        out.update(res)
        print(f"  문서 정보 {min(i + 50, len(titles))}/{len(titles)}")
        time.sleep(0.5)
    return out


# ---------------------------------------------------------------- 3) 위키데이터 보충
def claim_ids(entity, prop):
    vals = []
    for s in entity.get("claims", {}).get(prop, []):
        v = s.get("mainsnak", {}).get("datavalue", {}).get("value")
        if isinstance(v, dict) and "id" in v:
            vals.append(v["id"])
    return vals


def claim_year(entity, prop):
    for s in entity.get("claims", {}).get(prop, []):
        v = s.get("mainsnak", {}).get("datavalue", {}).get("value")
        if isinstance(v, dict) and "time" in v:
            m = re.match(r"[+-]?(\d{1,4})", v["time"])
            if m:
                return int(m.group(1))
    return None


def wikidata_entities(qids):
    """50개씩 묶어서 가져오고, 받은 것은 바로 캐시에 저장한다 (다시 돌리면 이어서)."""
    cache_path = OUT_DIR / "cache_wikidata.json"
    out = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    todo = sorted(set(qids) - set(out))
    print(f"  캐시 {len(out)}개, 새로 받을 것 {len(todo)}개")
    for i in range(0, len(todo), 50):
        try:
            data = api_get("www.wikidata.org", {
                "action": "wbgetentities", "ids": "|".join(todo[i:i + 50]),
                "props": "claims|labels", "languages": "ko|en",
            })
        except Exception as e:      # 한 묶음 실패해도 전체를 멈추지 않는다
            print(f"  !! 묶음 {i // 50 + 1} 실패({e}), 건너뜀 - 다시 실행하면 이어서 받음")
            continue
        for k, v in data.get("entities", {}).items():   # 필요한 속성만 남겨 캐시 크기 줄이기
            out[k] = {"labels": v.get("labels", {}),
                      "claims": {p: v.get("claims", {}).get(p, [])
                                 for p in COMPANY_PROPS + ["P495", "P571"]}}
        cache_path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
        print(f"  위키데이터 {min(i + 50, len(todo))}/{len(todo)}")
        time.sleep(3)   # 위키데이터 서버에 부담을 덜 주려고 천천히
    return out


# ---------------------------------------------------------------- 4) 합치기
QID_TO_COUNTRY = {v[2]: k for k, v in COUNTRIES.items()}


def country_from_categories(cats):
    """분류 이름에 'of France', 'French ' 같은 표현이 있으면 국가로 본다."""
    hits = set()
    for c in cats:
        for key, (cat_name, _ko, _q, adj) in COUNTRIES.items():
            if f"of {cat_name}" in c or re.search(rf"\b{adj} ", c):
                hits.add(key)
    return hits


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1~2단계 결과는 캐시에 저장해서, 다시 돌릴 때 위키백과를 또 긁지 않는다
    cache_pages = OUT_DIR / "cache_pages.json"
    if cache_pages.exists():
        cached = json.loads(cache_pages.read_text(encoding="utf-8"))
        found = {t: {"countries_from_cat": set(v["countries_from_cat"]), "tags": set(v["tags"])}
                 for t, v in cached["found"].items()}
        details = cached["details"]
        print(f"1~2) 캐시에서 문서 {len(details)}개 불러옴")
    else:
        print("1) 분류에서 브랜드 문서 모으는 중")
        found = collect_titles()
        print(f"2) 문서 {len(found)}개의 상세 정보 가져오는 중")
        details = page_details(found.keys())
        cache_pages.write_text(json.dumps({
            "found": {t: {"countries_from_cat": sorted(v["countries_from_cat"]), "tags": sorted(v["tags"])}
                      for t, v in found.items()},
            "details": details,
        }, ensure_ascii=False), encoding="utf-8")

    qids = [d.get("pageprops", {}).get("wikibase_item") for d in details.values()]
    print(f"3) 위키데이터 {len([q for q in qids if q])}개 보충하는 중")
    entities = wikidata_entities([q for q in qids if q])

    rows = []
    for title, d in details.items():
        if d.get("missing"):
            continue
        info = found.get(title, {"countries_from_cat": set(), "tags": set()})
        cats = [c["title"].removeprefix("Category:") for c in d.get("categories", [])]
        qid = d.get("pageprops", {}).get("wikibase_item")
        ent = entities.get(qid, {}) if qid else {}

        # 국가: 위키데이터 원산지(P495) > 위키데이터 국가(P17) > 분류 이름
        wd_c = [QID_TO_COUNTRY[q] for q in claim_ids(ent, "P495") + claim_ids(ent, "P17")
                if q in QID_TO_COUNTRY]
        countries = list(dict.fromkeys(wd_c)) or sorted(info["countries_from_cat"] | country_from_categories(cats))
        if not countries:
            continue   # 대상 국가가 아니면 제외

        # 'Bags (fashion)' 분류에는 가방 종류 문서(예: 크로스백)도 섞여 있어서
        # 회사/브랜드 흔적이 없는 문서는 뺀다.
        is_company = any(claim_ids(ent, p) for p in COMPANY_PROPS) or claim_year(ent, "P571") \
            or any("brand" in c.lower() or "compan" in c.lower() for c in cats)
        if not is_company:
            continue

        tags = set(info["tags"])
        for c in cats:   # 분류 이름으로 태그 보충
            lc = c.lower()
            if "shoe" in lc or "footwear" in lc: tags.add("신발")
            if "bag" in lc or "leather" in lc:   tags.add("가방")
            if "luxury" in lc:                   tags.add("럭셔리")
            if "outdoor" in lc:                  tags.add("아웃도어")
            if "sportswear" in lc or "sports" in lc: tags.add("스포츠")

        ko_title = next((l["title"] for l in d.get("langlinks", []) if l.get("lang") == "ko"), "")
        rows.append({
            "name_en": title,
            "name_ko": ko_title or ent.get("labels", {}).get("ko", {}).get("value", ""),
            "country": countries[0],
            "country_ko": COUNTRIES[countries[0]][1],
            "all_countries": "|".join(countries),
            "founded": claim_year(ent, "P571") or "",
            "tags": "|".join(sorted(tags)),
            "wikidata": qid or "",
            "enwiki": title,
            "kowiki": ko_title,
            "categories": "|".join(cats),
        })

    rows.sort(key=lambda r: (r["country"], r["name_en"]))
    with open(OUT_DIR / "brands.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with open(OUT_DIR / "brands.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)

    print(f"\n완료: 브랜드 {len(rows)}개 -> {OUT_DIR / 'brands.csv'}")
    by_country = {}
    for r in rows:
        by_country[r["country_ko"]] = by_country.get(r["country_ko"], 0) + 1
    for k, v in sorted(by_country.items(), key=lambda x: -x[1]):
        print(f"  {k}: {v}개 (한국어 문서 있음 "
              f"{sum(1 for r in rows if r['country_ko'] == k and r['kowiki'])}개)")


if __name__ == "__main__":
    main()
