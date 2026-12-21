"""
JSONL 에서 빠진 청크(제외된 브랜드 등)를 ChromaDB 에서도 지운다. 전체 재임베딩 없이 DB 와 JSONL 을 맞추는 용도.
실행: py -3.12 scripts/prune_db.py --model e5
"""

import argparse
import json
import sys
from pathlib import Path

import chromadb

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from embedder import MODELS  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=MODELS, default="e5")
    cfg = MODELS[ap.parse_args().model]
    folder = ROOT / cfg.get("jsonl_dir", "data/jsonl")
    keep = {json.loads(line)["id"] for fp in folder.glob("*.jsonl")
            for line in fp.read_text(encoding="utf-8").splitlines() if line.strip()}
    col = chromadb.PersistentClient(path=str(ROOT / cfg["db_dir"])).get_collection(cfg["collection"])
    ids = col.get(include=[])["ids"]
    drop = [i for i in ids if i not in keep]
    for i in range(0, len(drop), 500):
        col.delete(ids=drop[i:i + 500])
    print(f"DB {len(ids):,}개 중 {len(drop):,}개 삭제 -> {col.count():,}개 (JSONL {len(keep):,}개)")


if __name__ == "__main__":
    main()
