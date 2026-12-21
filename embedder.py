"""
임베딩 모델 (DB 만들 때와 질문할 때 반드시 같은 모델·같은 방식이어야 하므로 한 파일로 공유)

- ko : jhgan/ko-sroberta-multitask  (수업 예제 모델, 한국어 전용)
- e5 : intfloat/multilingual-e5-small (다국어 모델, 한국어 질문 <-> 영어 본문 검색 가능)
       e5 는 학습 방식상 문서 앞에 "passage: ", 질문 앞에 "query: " 를 붙여야 성능이 나온다.
두 모델 모두 수업 코드와 같이 last_hidden_state 의 mean pooling 을 사용한다.
"""

import torch
from transformers import AutoModel, AutoTokenizer

MODELS = {
    "ko": {"name": "jhgan/ko-sroberta-multitask", "collection": "brands_ko_sroberta", "db_dir": "chroma_ko",
           "query_prefix": "", "passage_prefix": ""},
    "e5": {"name": "intfloat/multilingual-e5-small", "collection": "brands_e5_small", "db_dir": "chroma",
           "query_prefix": "query: ", "passage_prefix": "passage: "},
    # 청크 크기 비교 실험용: 같은 e5 모델, 800자·overlap 150자로 자른 JSONL (data/jsonl_800) 로 만든 별도 DB
    "e5_800": {"name": "intfloat/multilingual-e5-small", "collection": "brands_e5_800", "db_dir": "chroma_800",
               "query_prefix": "query: ", "passage_prefix": "passage: ", "jsonl_dir": "data/jsonl_800"},
}
MAX_LENGTH = 512


class Embedder:
    def __init__(self, key="e5"):
        self.cfg = MODELS[key]
        self.tokenizer = AutoTokenizer.from_pretrained(self.cfg["name"])
        self.model = AutoModel.from_pretrained(self.cfg["name"])
        self.model.eval()

    def count_truncated(self, texts):
        ids = self.tokenizer([self.cfg["passage_prefix"] + t for t in texts], truncation=False)["input_ids"]
        return sum(1 for x in ids if len(x) > MAX_LENGTH)

    def _embed(self, texts):
        with torch.no_grad():
            tok = self.tokenizer(texts, return_tensors="pt", truncation=True,
                                 padding=True, max_length=MAX_LENGTH)
            hidden = self.model(**tok).last_hidden_state                 # (B, T, H)
            mask = tok["attention_mask"].unsqueeze(-1).to(hidden.dtype)  # 패딩 위치는 평균에서 제외
            vec = (hidden * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1e-9)
        return vec.tolist()

    def embed_passages(self, texts):
        return self._embed([self.cfg["passage_prefix"] + t for t in texts])

    def embed_query(self, text):
        return self._embed([self.cfg["query_prefix"] + text])[0]
