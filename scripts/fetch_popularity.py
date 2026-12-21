"""
2-2단계: 브랜드 인지도(대중성) 지표 수집

"스페인에서 대중적인 가방 브랜드는?" 같은 질문에 답하려면 '얼마나 알려졌는가'를 숫자로 알아야 한다.
공개 데이터로 구할 수 있는 두 가지 지표를 쓴다.

  1) langs        : 이 브랜드 문서가 있는 위키백과 언어 수 (위키데이터 sitelinks) -> 세계적 인지도
  2) local_views  : 그 나라 언어 위키백과에서 최근 60일 조회수 -> 그 나라 사람들의 관심도
                    (prop=pageviews 로 50개 문서씩 묶어서 요청. 문서별 REST 조회수 API 는 429 차단을 당해서 바꿈)
                    (스페인 브랜드 -> 스페인어 위키백과, 한국 브랜드 -> 한국어 위키백과 ...)
                    영국·미국은 영어 위키백과 (전 세계 사용자가 섞여 있다는 한계가 있음)

출력: data/popularity.json  {위키데이터ID: {"langs": 41, "local_wiki": "eswiki", "local_title": "...", "local_views": 123456}}

실행:  py -3.12 scripts/fetch_popularity.py
"""

import json
import time
from pathlib import Path

from fetch_brands import api_get

DATA = Path(__file__).resolve().parent.parent / "data"
OUT = DATA / "popularity.json"
LOCAL_WIKI = {"France": "fr", "Italy": "it", "South Korea": "ko", "Japan": "ja",
              "United Kingdom": "en", "United States": "en", "Germany": "de", "Spain": "es"}


def fetch_sitelinks(qids):
    result = {}
    for i in range(0, len(qids), 50):
        data = api_get("www.wikidata.org", {"action": "wbgetentities", "ids": "|".join(qids[i:i + 50]),
                                            "props": "sitelinks"})
        for qid, ent in data.get("entities", {}).items():
            links = ent.get("sitelinks", {}) or {}
            wikis = {k: v["title"] for k, v in links.items()
                     if k.endswith("wiki") and k not in ("commonswiki", "specieswiki")}
            result[qid] = wikis
        print(f"  sitelinks {min(i + 50, len(qids))}/{len(qids)}", flush=True)
        time.sleep(1)
    return result


def fetch_views_batch(lang, titles):
    """문서 최대 50개 -> {제목: 최근 60일 조회수 합}
    한 번의 응답에 모든 문서의 조회수가 오지 않으므로 continue 토큰을 따라가며 모은다."""
    params = {"action": "query", "prop": "pageviews", "pvipdays": 60,
              "titles": "|".join(titles), "redirects": 1}
    alias, views, cont = {t: t for t in titles}, {}, {}
    while True:
        q_all = api_get(f"{lang}.wikipedia.org", {**params, **cont})
        q = q_all.get("query", {})
        for key in ("normalized", "redirects"):
            for n in q.get(key, []):
                alias = {k: (n["to"] if v == n["from"] else v) for k, v in alias.items()}
        for p in q.get("pages", []):
            if p.get("pageviews"):
                views[p["title"]] = sum(v or 0 for v in p["pageviews"].values())
        if "continue" not in q_all:
            break
        cont = q_all["continue"]
        time.sleep(0.5)
    return {t: views.get(alias[t], 0) for t in titles}


def main():
    brands = json.loads((DATA / "brands_clean.json").read_text(encoding="utf-8"))
    brands = [b for b in brands if b["doc_type"] == "브랜드" and b["wikidata"]]
    pop = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}

    need = sorted({b["wikidata"] for b in brands if b["wikidata"] not in pop})
    print(f"[1/2] 위키데이터 sitelinks: {len(need)}개")
    links = fetch_sitelinks(need) if need else {}
    for b in brands:
        q = b["wikidata"]
        if q in links:
            lang = LOCAL_WIKI.get(b["country"], "en")
            pop[q] = {"langs": len(links[q]), "local_wiki": f"{lang}wiki",
                      "local_title": links[q].get(f"{lang}wiki", ""), "local_views": None}
    OUT.write_text(json.dumps(pop, ensure_ascii=False), encoding="utf-8")

    todo = [q for q, v in pop.items() if v["local_views"] is None]
    print(f"[2/2] 현지 언어 위키백과 조회수(최근 60일): {len(todo)}개")
    for q in todo:
        if not pop[q]["local_title"]:
            pop[q]["local_views"] = 0
    by_wiki = {}
    for q in todo:
        if pop[q]["local_title"]:
            by_wiki.setdefault(pop[q]["local_wiki"][:-4], []).append(q)
    for lang, qs in by_wiki.items():
        for i in range(0, len(qs), 50):
            part = qs[i:i + 50]
            views = fetch_views_batch(lang, [pop[q]["local_title"] for q in part])
            for q in part:
                pop[q]["local_views"] = views.get(pop[q]["local_title"], 0)
            print(f"  {lang}wiki {min(i + 50, len(qs))}/{len(qs)}", flush=True)
            time.sleep(1)
    OUT.write_text(json.dumps(pop, ensure_ascii=False), encoding="utf-8")
    print(f"완료: {len(pop)}개 -> {OUT.name}")


if __name__ == "__main__":
    main()
