"""
4단계: JSONL 폴더 -> 임베딩 -> ChromaDB 생성   (수업 chromaDB_build.py 를 이 프로젝트에 맞게 고친 것)

수업 코드와 같은 점
  - 한 줄(line) = 한 chunk, mean pooling(attention_mask 로 패딩 제외), cosine 거리, max_length 512
수업 코드와 다른 점
  - metadata 를 평평하게(브랜드, 국가, 품목 플래그 ...) 저장해서 검색할 때 where 필터로 쓸 수 있게 함
  - --model 로 임베딩 모델을 고를 수 있음 (ko: 수업 모델 / e5: 다국어 모델) -> 두 모델 비교 실험용

실행:
  py -3.12 scripts/build_db.py --model e5
  py -3.12 scripts/build_db.py --model ko
  py -3.12 scripts/build_db.py --model e5_800   (make_jsonl.py --size 800 --overlap 150 --out data/jsonl_800 먼저)
"""

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from embedder import MODELS, Embedder   # noqa: E402  (앱과 같은 임베딩 코드를 공유)

JSONL_DIR = ROOT / "data" / "jsonl"
BATCH = 32


def load_chunks(folder):
    chunks = []
    for fp in sorted(folder.glob("*.jsonl")):
        n0 = len(chunks)
        for line in fp.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                chunks.append((r["id"], r["page_content"], r["metadata"]))
        print(f"  {fp.name}: {len(chunks) - n0:,} chunks")
    return chunks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=MODELS, default="e5")
    args = ap.parse_args()
    import chromadb

    cfg = MODELS[args.model]
    jsonl_dir = ROOT / cfg["jsonl_dir"] if cfg.get("jsonl_dir") else JSONL_DIR
    print(f"[1/3] JSONL 읽는 중: {jsonl_dir}")
    chunks = load_chunks(jsonl_dir)
    if not chunks:
        sys.exit("[오류] chunk 가 없습니다. make_jsonl.py 를 먼저 실행하세요.")

    print(f"[2/3] 임베딩 모델 로딩: {cfg['name']}")
    emb = Embedder(args.model)
    n_trunc = emb.count_truncated([c[1] for c in chunks])
    print(f"  {n_trunc:,}개 chunk 가 512 토큰을 넘어 뒤쪽이 잘려 임베딩됩니다 (원문은 전체 저장)")

    db_dir = ROOT / cfg["db_dir"]
    print(f"[3/3] ChromaDB 저장: {db_dir} / {cfg['collection']}")
    client = chromadb.PersistentClient(path=str(db_dir))
    try:
        client.delete_collection(cfg["collection"])
        print("  기존 컬렉션 삭제 후 새로 생성")
    except Exception:
        pass
    col = client.create_collection(cfg["collection"], metadata={"hnsw:space": "cosine"})

    t0 = time.time()
    for i in range(0, len(chunks), BATCH):
        batch = chunks[i:i + BATCH]
        col.add(ids=[b[0] for b in batch],
                documents=[b[1] for b in batch],
                metadatas=[b[2] for b in batch],
                embeddings=emb.embed_passages([b[1] for b in batch]))
        done = i + len(batch)
        if done % (BATCH * 20) == 0 or done == len(chunks):
            el = time.time() - t0
            print(f"  {done:,}/{len(chunks):,}  ({el:.0f}s, 남은 시간 약 {el / done * (len(chunks) - done):.0f}s)")
    print(f"완료: {col.count():,} documents")


if __name__ == "__main__":
    main()
