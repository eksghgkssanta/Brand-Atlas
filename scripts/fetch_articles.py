"""
2단계: 브랜드별 위키백과 본문을 가져온다. (한국어 문서가 있으면 한국어, 영어 문서도 함께)

흐름
  1) data/brands_clean.json 의 브랜드(doc_type == '브랜드')만 대상으로 한다.
  2) MediaWiki API (prop=revisions) 로 문서 원문(wikitext)을 50개씩 묶어서 받는다.
     - 처음에는 평문을 주는 prop=extracts 를 썼는데, 요청 1번에 문서 1개만 줘서
       1,900번 요청 -> 429(요청 과다) 차단을 당했다. 묶음 요청으로 바꿔 요청 수를 약 40번으로 줄였다.
  3) mwparserfromhell 로 틀(템플릿)·각주·표·그림을 지우고 평문으로 바꾼다.
     섹션 제목은 '== 제목 ==' 형태로 남겨 다음 단계(섹션 파싱)에서 쓴다.
  4) 결과를 data/cache_articles_{en,ko}.json 에 저장한다. (끊겨도 이어서 받을 수 있음)

실행:  py -3.12 scripts/fetch_articles.py
"""

import json
import re
import time
from pathlib import Path

import mwparserfromhell as mwp

from fetch_brands import api_get   # 1단계에서 만든 요청 함수(429 재시도 포함) 재사용

DATA = Path(__file__).resolve().parent.parent / "data"
BATCH = 50
DROP_LINK_PREFIX = ("file:", "image:", "파일:", "그림:", "category:", "분류:", "media:")
DROP_TAGS = {"ref", "gallery", "table", "references", "math", "timeline", "imagemap", "score"}


def wikitext_to_plain(text):
    """wikitext -> '== 섹션 ==' 표시가 남은 평문"""
    code = mwp.parse(text)
    for node in code.filter_templates(recursive=False):       # {{인포박스}}, {{각주}} 등
        try:
            code.remove(node)
        except ValueError:
            pass
    for node in code.filter_tags(recursive=True):             # <ref>, <gallery>, 표 ...
        if str(node.tag).lower() in DROP_TAGS:
            try:
                code.remove(node)
            except ValueError:
                pass
    for node in code.filter_wikilinks(recursive=True):        # [[파일:..]], [[분류:..]]
        if str(node.title).strip().lower().startswith(DROP_LINK_PREFIX):
            try:
                code.remove(node)
            except ValueError:
                pass

    out = []
    for sec in code.get_sections(flat=True, include_lead=True):
        heads = sec.filter_headings(recursive=False)
        if heads:
            h = heads[0]
            title = h.title.strip_code().strip()
            sec.remove(h)
            out.append(f"\n{'=' * h.level} {title} {'=' * h.level}")
        body = sec.strip_code(normalize=True, collapse=True)
        body = re.sub(r"\{\|.*?\|\}", "", body, flags=re.S)    # 남은 표 문법
        body = re.sub(r"\n{3,}", "\n\n", body).strip()
        if body:
            out.append(body)
    return "\n".join(out).strip()


def fetch_batch(host, titles):
    """제목 최대 50개 -> {요청한 제목: 평문}"""
    data = api_get(host, {
        "action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main",
        "titles": "|".join(titles), "redirects": 1,
    })
    q = data.get("query", {})
    # 요청 제목 -> 실제 문서 제목 (표기 정규화, 넘겨주기 따라가기)
    alias = {t: t for t in titles}
    for n in q.get("normalized", []):
        alias = {k: (n["to"] if v == n["from"] else v) for k, v in alias.items()}
    for r in q.get("redirects", []):
        alias = {k: (r["to"] if v == r["from"] else v) for k, v in alias.items()}
    texts = {}
    for p in q.get("pages", []):
        revs = p.get("revisions")
        if revs:
            texts[p["title"]] = revs[0]["slots"]["main"].get("content", "")
    return {t: wikitext_to_plain(texts[alias[t]]) if alias[t] in texts else "" for t in titles}


def fetch_all(lang, titles):
    host = f"{lang}.wikipedia.org"
    path = DATA / f"cache_articles_{lang}.json"
    cache = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    todo = [t for t in titles if t not in cache]
    print(f"[{lang}] 전체 {len(titles)}개, 캐시 {len(titles) - len(todo)}개, 새로 받을 문서 {len(todo)}개")
    for i in range(0, len(todo), BATCH):
        cache.update(fetch_batch(host, todo[i:i + BATCH]))
        path.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
        print(f"  ...{min(i + BATCH, len(todo))}/{len(todo)}", flush=True)
        time.sleep(2)                               # 서버 배려
    empty = sum(1 for t in titles if not cache.get(t))
    print(f"[{lang}] 완료 (본문 없음 {empty}개)")


def main():
    brands = json.loads((DATA / "brands_clean.json").read_text(encoding="utf-8"))
    brands = [b for b in brands if b["doc_type"] == "브랜드"]
    fetch_all("ko", sorted({b["kowiki"] for b in brands if b["kowiki"]}))
    fetch_all("en", sorted({b["enwiki"] for b in brands if b["enwiki"]}))


if __name__ == "__main__":
    main()
