"""
JSONL 과 ChromaDB 를 맞춘다 (전체를 다시 임베딩하지 않고 '달라진 문서만' 갱신)

  - JSONL 에만 있는 문서 -> 임베딩해서 추가
  - 본문 또는 metadata 가 달라진 문서 -> 다시 임베딩해서 덮어쓰기
  - DB 에만 남아 있는 문서 -> 삭제
임베딩 전체 재생성은 e5 로 약 14분, ko 로 약 50분(CPU) 걸리지만, 일부만 바뀌었을 때는 이 스크립트가 훨씬 빠르다.
단, 임베딩 모델이나 청킹 방식을 바꿨다면 build_db.py 로 전체를 다시 만들어야 한다.

실행:  py -3.12 scripts/sync_db.py --model e5
       py -3.12 scripts/sync_db.py --model e5 --dry-run   (바뀔 개수만 보기)
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")
from embedder import MODELS, Embedder   # noqa: E402

BATCH = 32


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=MODELS, default="e5")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    import chromadb

    cfg = MODELS[args.model]
    jsonl_dir = ROOT / cfg["jsonl_dir"] if cfg.get("jsonl_dir") else ROOT / "data" / "jsonl"
    want = {}
    for fp in sorted(jsonl_dir.glob("*.jsonl")):
        for line in fp.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                want[r["id"]] = (r["page_content"], r["metadata"])

    col = chromadb.PersistentClient(path=str(ROOT / cfg["db_dir"])).get_collection(cfg["collection"])
    got = col.get(include=["documents", "metadatas"])
    have = {i: (d, m) for i, d, m in zip(got["ids"], got["documents"], got["metadatas"])}

    add = [i for i in want if i not in have]
    drop = [i for i in have if i not in want]
    change = [i for i in want if i in have and (have[i][0] != want[i][0] or have[i][1] != want[i][1])]
    print(f"{args.model}: JSONL {len(want):,} / DB {len(have):,}  ->  추가 {len(add)}, 수정 {len(change)}, 삭제 {len(drop)}")
    if args.dry_run or not (add or change or drop):
        return

    if drop:
        col.delete(ids=drop)
    todo = add + change
    if todo:
        emb = Embedder(args.model)
        for i in range(0, len(todo), BATCH):
            ids = todo[i:i + BATCH]
            col.upsert(ids=ids, documents=[want[j][0] for j in ids], metadatas=[want[j][1] for j in ids],
                       embeddings=emb.embed_passages([want[j][0] for j in ids]))
            print(f"  {min(i + BATCH, len(todo)):,}/{len(todo):,}")
    print(f"완료: DB {col.count():,}건")


if __name__ == "__main__":
    main()
