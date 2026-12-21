"""
근거 검증: 벡터 DB(ChromaDB)에 들어간 문서가 '출처가 있는 근거'로 제대로 들어갔는지 기계적으로 확인한다.

  1. JSONL 모든 chunk: id 중복 없음, 본문 비어 있지 않음, source 가 http(s) URL, brand 있음
  2. 제품 chunk: source_id 가 sources.csv 에 있고, URL·근거 유형(source_type)·수집일이 sources.csv/products.csv 와 같음
  3. 제품 chunk 본문에 products.csv / offers.csv 의 값(소재·크기·무게·보증·기타·가격)이 그대로 들어 있음
     값이 unknown 인 항목은 본문에 '미확인'으로 적혀 있고, 없는 값을 지어내지 않았는지(숫자 무게가 unknown 인데 g 가 있는 경우)
  4. offers.csv: source_id 존재, 외화 환산(가격 x 환율 = total_krw) 일치, 관측일 있음
  5. ChromaDB(e5) 가 JSONL 과 같은 id·본문·출처를 갖고 있음 (DB 가 최신인지)

실행:  py -3.12 scripts/verify_evidence.py [--db chroma|chroma_ko]
"""

import argparse
import csv
import glob
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.stdout.reconfigure(encoding="utf-8")

fails, warns = [], []


def fail(msg):
    fails.append(msg)


def read_csv(name):
    with (DATA / name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="chroma")
    ap.add_argument("--collection", default=None)
    args = ap.parse_args()

    rows = []
    for fp in sorted(glob.glob(str(DATA / "jsonl" / "*.jsonl"))):
        for line in open(fp, encoding="utf-8"):
            if line.strip():
                rows.append(json.loads(line))
    sources = {s["source_id"]: s for s in read_csv("sources.csv")}
    products = {p["product_id"]: p for p in read_csv("products.csv")}
    offers = read_csv("offers.csv")

    # 1 ---------------------------------------------------------------- 전체 chunk
    ids = Counter(r["id"] for r in rows)
    dup = [i for i, n in ids.items() if n > 1]
    if dup:
        fail(f"[1] id 중복 {len(dup)}건: {dup[:3]}")
    for r in rows:
        m = r["metadata"]
        if not r["page_content"].strip():
            fail(f"[1] 본문 없음: {r['id']}")
        if not str(m.get("source", "")).startswith(("http://", "https://")):
            fail(f"[1] source URL 이 없음/이상함: {r['id']} -> {m.get('source')!r}")
        if not m.get("brand"):
            fail(f"[1] brand 없음: {r['id']}")
    wiki = [r for r in rows if not r["metadata"].get("source_type")]
    print(f"[1] 전체 chunk {len(rows):,}건 (위키백과 {len(wiki):,} + 제품·공식몰 {len(rows) - len(wiki)}), id 중복 {len(dup)}건")
    nowiki = [r for r in wiki if "wikipedia.org" not in r["metadata"]["source"]]
    print(f"    위키 chunk 중 wikipedia.org 가 아닌 출처: {len(nowiki)}건")

    # 2·3 ------------------------------------------------------------ 제품 chunk
    prod_chunks = [r for r in rows if r["metadata"].get("product_id")]
    official = [r for r in rows if r["metadata"].get("source_type") and not r["metadata"].get("product_id")]
    seen = set()
    for r in prod_chunks:
        m, text = r["metadata"], r["page_content"]
        pid = m["product_id"]
        seen.add(pid)
        p, src = products.get(pid), sources.get(m.get("source_id"))
        if not p:
            fail(f"[2] products.csv 에 없는 제품: {pid}")
            continue
        if not src:
            fail(f"[2] sources.csv 에 없는 source_id: {pid} -> {m.get('source_id')}")
            continue
        if m["source"] != src["url"]:
            fail(f"[2] URL 불일치 {pid}: chunk={m['source']} sources.csv={src['url']}")
        if m["source_type"] != p["source_type"] or m["source_type"] != src["source_type"]:
            fail(f"[2] 근거 유형 불일치 {pid}: chunk={m['source_type']} products={p['source_type']} sources={src['source_type']}")
        if m["retrieved_at"] != src["retrieved_at"]:
            fail(f"[2] 수집일 불일치 {pid}: chunk={m['retrieved_at']} sources={src['retrieved_at']}")
        if p["source_id"] != m["source_id"]:
            fail(f"[2] source_id 불일치 {pid}")
        # 3: 값이 본문에 들어 있나
        for col in ("material", "dimensions_cm", "warranty", "other_claims"):
            v = p[col].strip().rstrip(".")
            if v.startswith("unknown"):          # 'unknown (이유)' 는 본문에 '미확인 (이유)' 로 들어간다 (make_products.py 의 v())
                v = "미확인" + v[len("unknown"):] if v != "unknown" else ""
            if v and v not in text:
                fail(f"[3] {pid}.{col} 값이 chunk 본문에 없음: {v[:40]!r}")
        w = p["weight_g"].strip()
        if w and w.lower() != "unknown" and f"{w}g" not in text:
            fail(f"[3] {pid}.weight_g={w} 가 본문에 없음")
        if (not w or w.lower() == "unknown") and "무게:" in text and "무게: 미확인" not in text:
            fail(f"[3] {pid}: CSV 에 무게가 없는데 본문에는 무게가 적혀 있음 (지어낸 값?)")
        for col, label in (("lining", "안감"), ("closure", "여밈"), ("water_resistance", "방수·발수"), ("construction", "구조·봉제")):
            known = p[col].strip() and not p[col].strip().lower().startswith("unknown")
            if not known and f"{label}: 미확인" not in text:
                fail(f"[3] {pid}.{col} 는 미확인인데 본문에 '{label}: 미확인' 표시가 없음")
        for o in (o for o in offers if o["product_id"] == pid):
            price = f"{int(float(o['price'])):,} {o['currency']}"
            if price not in text:
                fail(f"[3] {pid} 가격 {price} 가 본문에 없음")
    missing = set(products) - seen
    if missing:
        fail(f"[2] products.csv 에는 있는데 chunk 가 없는 제품: {sorted(missing)}")
    print(f"[2·3] 제품 chunk {len(prod_chunks)}건 ↔ products.csv {len(products)}건: 출처·URL·근거 유형·수집일·값 일치 검사 완료")
    for r in official:
        m = r["metadata"]
        s = sources.get(m.get("source_id"))
        if not s or s["url"] != m["source"] or s["retrieved_at"] != m["retrieved_at"]:
            fail(f"[2] 공식 자료 chunk 출처 불일치: {r['id']}")
    print(f"      브랜드 공식 자료 chunk {len(official)}건 출처 대조 완료")

    # 4 ---------------------------------------------------------------- offers
    for o in offers:
        if o["source_id"] not in sources:
            fail(f"[4] offers source_id 없음: {o['product_id']} {o['source_id']}")
        if not o["observed_at"]:
            fail(f"[4] 관측일 없음: {o['product_id']}")
        if o["product_id"] not in products:
            fail(f"[4] offers 의 제품이 products.csv 에 없음: {o['product_id']}")
        try:
            calc = float(o["price"]) * float(o["fx_rate"])
            if abs(calc - float(o["total_krw"])) > max(1.0, calc * 0.001):
                fail(f"[4] 환산 불일치 {o['product_id']}: {o['price']} x {o['fx_rate']} = {calc:,.0f} ≠ {o['total_krw']}")
        except ValueError:
            fail(f"[4] 숫자 변환 실패: {o['product_id']}")
    print(f"[4] offers {len(offers)}건: 출처·관측일·환산(가격 x 환율 = 원화) 검사 완료")
    unused = set(sources) - {p["source_id"] for p in products.values()} - {o["source_id"] for o in offers} \
        - {r["metadata"].get("source_id") for r in official} - {"SRC_FX"}
    if unused:
        warns.append(f"sources.csv 에 있지만 어디서도 쓰이지 않는 출처: {sorted(unused)}")

    # 5 ---------------------------------------------------------------- DB 일치
    import chromadb
    cdir = ROOT / args.db
    client = chromadb.PersistentClient(path=str(cdir))
    col = client.get_collection(args.collection or client.list_collections()[0].name)
    got = col.get(include=["documents", "metadatas"])
    db = {i: (d, m) for i, d, m in zip(got["ids"], got["documents"], got["metadatas"])}
    js = {r["id"]: r for r in rows}
    print(f"[5] {args.db}: DB {len(db):,}건 / JSONL {len(js):,}건")
    only_js, only_db = set(js) - set(db), set(db) - set(js)
    if only_js:
        fail(f"[5] JSONL 에는 있고 DB 에는 없음: {len(only_js)}건 (DB 가 오래됨 — build_db.py 다시 실행)")
    if only_db:
        fail(f"[5] DB 에는 있고 JSONL 에는 없음: {len(only_db)}건")
    diff = [i for i in set(js) & set(db)
            if db[i][0] != js[i]["page_content"] or db[i][1].get("source") != js[i]["metadata"]["source"]]
    if diff:
        fail(f"[5] 본문/출처가 JSONL 과 다른 문서 {len(diff)}건: {diff[:3]}")

    print()
    for w in warns:
        print("주의:", w)
    if fails:
        print(f"실패 {len(fails)}건")
        for f in fails[:40]:
            print(" ✗", f)
        sys.exit(1)
    print("✓ 모든 검사 통과 — 모든 chunk 에 출처 URL 이 있고, 제품 값은 CSV 와 본문이 일치하며, 모르는 값은 '미확인'으로 표시됨")


if __name__ == "__main__":
    main()
