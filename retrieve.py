"""
검색 (기획서 08: 질문 임베딩 -> where 필터 -> 유사도 검색 -> 중복 제거, 비교는 대상별 별도 검색)

  analyze()            질문에서 브랜드명 / 국가 / 품목 / 의도(대중성·역사) 찾기
  retrieve()           브랜드 설명용 문서 검색 (메타데이터 필터 + 벡터 유사도 + 재정렬)
  retrieve_products()  추천·비교 대상 제품의 근거 문서만 따로 검색 (product_id 필터)
  retrieve_brand()     비교할 브랜드 하나의 문서만 따로 검색
"""

import math
import os
import re
from pathlib import Path

import chromadb

from embedder import MODELS, Embedder

ROOT = Path(__file__).resolve().parent
EMBED_KEY = os.environ.get("EMBED_MODEL", "e5")
TOP_K = 5
CHUNKS_PER_BRAND = 2
POP_WEIGHT, POP_WEIGHT_POPULAR = 0.02, 0.15   # 관심도 가산점: 평소엔 아주 작게, '대중·국민·인기'를 물을 때만 크게

COUNTRY_WORDS = {
    "프랑스": ["프랑스", "불란서", "파리", "france", "french"],
    "이탈리아": ["이탈리아", "이태리", "밀라노", "로마", "피렌체", "italy", "italian"],
    "대한민국": ["한국", "대한민국", "국내 브랜드", "서울", "korea", "korean"],
    "일본": ["일본", "도쿄", "오사카", "japan", "japanese"],
    "영국": ["영국", "런던", "uk", "britain", "british", "england"],
    "미국": ["미국", "뉴욕", "usa", "america", "american"],
    "독일": ["독일", "베를린", "뮌헨", "germany", "german"],
    "스페인": ["스페인", "마드리드", "바르셀로나", "spain", "spanish"],
}
TAG_WORDS = {
    "is_bag": ["가방", "백팩", "핸드백", "크로스백", "토트백", "숄더백", "클러치", "지갑", "bag"],
    "is_shoe": ["신발", "운동화", "구두", "스니커즈", "부츠", "샌들", "로퍼", "shoe", "sneaker"],
    "is_outdoor": ["아웃도어", "등산", "캠핑", "트레킹", "outdoor"],
    "is_sports": ["스포츠", "운동복", "트레이닝", "스포츠웨어", "sports"],
    "is_luxury": ["럭셔리", "명품", "고급", "luxury"],
    "is_highfashion": ["하이패션", "디자이너 브랜드", "high fashion"],
}
HISTORY_WORDS = ["역사", "언제", "창립", "설립", "유래", "시작", "창업", "누가 만들", "기원", "연혁", "몇 년"]
POPULAR_WORDS = ["대중", "국민", "인기", "유명", "많이", "흔", "잘 나가", "잘나가", "대표", "핫한", "필수",
                 "사 오", "사오", "사가", "쇼핑", "기념품", "현지인", "popular"]
MASS_WORDS = ["대중", "국민", "가성비", "저렴", "싼", "합리적", "데일리", "일상", "부담 없"]


def _norm(s):
    return re.sub(r"\s+", "", s.lower())


def popularity_score(m):
    """0~1. 현지 언어 위키백과 조회수(로그)와 언어판 수를 반반. '찾아본 정도'이지 판매량·인지도 자체가 아님"""
    views = math.log10((m.get("local_views") or 0) + 1) / 6
    langs = min(m.get("langs") or 0, 60) / 60
    return min(1.0, 0.5 * views + 0.5 * langs)


class Retriever:
    def __init__(self, embed_key=EMBED_KEY):
        self.embedder = Embedder(embed_key)
        client = chromadb.PersistentClient(path=str(ROOT / MODELS[embed_key]["db_dir"]))
        self.col = client.get_collection(MODELS[embed_key]["collection"])
        self._build_brand_index()

    def _build_brand_index(self):
        """프로필·공식몰 카드에서 브랜드 이름(영/한)을 모아 질문 속 브랜드명 찾기에 쓴다.
        같은 브랜드가 위키백과('Longchamp (company)')와 공식몰('Longchamp')에 다른 값으로 있어도 함께 잡힌다."""
        metas = self.col.get(where={"section_type": "프로필"}, include=["metadatas"])["metadatas"]
        self.names = {}                                      # 정규화 이름 -> {brand 값들}
        for m in metas:
            for name in {m["brand"], m.get("brand_ko") or ""}:
                name = re.sub(r"\s*\(.*?\)\s*", "", name).strip()
                if len(_norm(name)) >= 2:
                    self.names.setdefault(_norm(name), set()).add(m["brand"])
        self.name_list = sorted(self.names, key=len, reverse=True)
        self.n_brands = len({m["brand"] for m in metas})

    def analyze(self, question):
        q, qn = question.lower(), _norm(question)
        found, used = [], []
        for name in self.name_list:
            if any(name in u and name != u for u in used):         # 더 긴 이름의 일부면 건너뜀
                continue
            if re.fullmatch(r"[a-z0-9&.'+-]+", name):
                pattern = r"\s*".join(re.escape(ch) for ch in name)
                hit = re.search(rf"(?<![a-z0-9]){pattern}(?![a-z0-9])", q)
            else:
                hit = name in qn
            if hit:
                used.append(name)
                found += [b for b in sorted(self.names[name]) if b not in found]
        countries = [c for c, ws in COUNTRY_WORDS.items()
                     if any(re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", q) for w in ws)]
        tags = [t for t, ws in TAG_WORDS.items() if any(w in q for w in ws)]
        return {"brands": found[:6], "brand_names": used[:3], "countries": countries, "tags": tags,
                "history": any(w in q for w in HISTORY_WORDS),
                "popular": any(w in q for w in POPULAR_WORDS),
                "mass": any(w in q for w in MASS_WORDS) and "is_luxury" not in tags}

    # ------------------------------------------------------------ 기본 검색
    def query(self, qvec, where, n):
        try:
            r = self.col.query(query_embeddings=[qvec], n_results=n, where=where,
                               include=["documents", "metadatas", "distances"])
        except Exception:
            return []
        return [{"id": i, "content": d, "metadata": m, "distance": dist}
                for i, d, m, dist in zip(r["ids"][0], r["documents"][0], r["metadatas"][0], r["distances"][0])]

    @staticmethod
    def chunk_score(d, info):
        """청크 점수 = 코사인 유사도 + 섹션 종류 보정 (역사를 묻지 않으면 역사 감점, 제품 정보 가점)"""
        s = 1 - d["distance"]
        st = d["metadata"].get("section_type", "")
        if not info.get("history"):
            if st == "역사":
                s -= 0.04
            elif st in ("제품스펙", "제품카드", "제품특징", "프로필"):
                s += 0.02
        return s

    @staticmethod
    def dedupe(docs):
        """overlap 때문에 같은 문서의 이웃 청크가 거의 같은 내용으로 함께 뽑히는 것을 막는다"""
        out = []
        for d in docs:
            body = d["content"].split("\n", 1)[-1]
            if any(body[:120] in o["content"] or o["content"].split("\n", 1)[-1][:120] in body for o in out):
                continue
            out.append(d)
        return out

    # ------------------------------------------------------------ 브랜드 설명용
    def retrieve(self, question, k=TOP_K, use_filter=True, info=None):
        info = info or self.analyze(question)
        if not use_filter:
            info = {**info, "brands": [], "countries": [], "tags": []}
        qvec = self.embedder.embed_query(question)

        if info["brands"]:                                        # 브랜드를 콕 집은 질문
            b = info["brands"]
            where = {"brand": b[0]} if len(b) == 1 else {"brand": {"$in": b}}
            docs = self.query(qvec, where, k * 4)
            for d in docs:
                d["score"], d["filter"] = self.chunk_score(d, info), "브랜드 필터"
            docs = self.dedupe(sorted(docs, key=lambda d: -d["score"]))
            return docs[:k], info

        cands = {}                                                # 추천·탐색: 브랜드 단위로 점수
        plans = self.plans(info)
        for level, (where, label) in enumerate(plans):
            for d in self.query(qvec, where, 80):
                d["score"], d["filter"] = self.chunk_score(d, info), label
                c = cands.setdefault(d["metadata"]["brand"], {"chunks": [], "level": level})
                if d["id"] not in {x["id"] for x in c["chunks"]}:
                    c["chunks"].append(d)
            if len(cands) >= max(3 * k, 15):
                break
        ranked = []
        for brand, c in cands.items():
            c["chunks"].sort(key=lambda d: -d["score"])
            m = c["chunks"][0]["metadata"]
            score = c["chunks"][0]["score"]
            score += (POP_WEIGHT_POPULAR if info["popular"] else POP_WEIGHT) * popularity_score(m)
            if info["mass"] and m.get("is_luxury"):
                score -= 0.04
            ranked.append((c["level"], score, c["chunks"]))
        # 조건을 더 많이 만족한 브랜드가 먼저, 완화된 검색 결과는 남은 자리만 채운다
        ranked.sort(key=lambda x: (x[0], -x[1]))
        ranked = [(score, chunks) for _, score, chunks in ranked]
        docs = []
        for score, chunks in ranked[:k]:
            for d in self.dedupe(chunks)[:CHUNKS_PER_BRAND]:
                d["brand_score"] = score
                docs.append(d)
        return docs, info

    @staticmethod
    def plans(info):
        """조건을 다 건 검색부터, 결과가 모자라면 조건을 하나씩 푼다"""
        c, tags = info["countries"], info["tags"]
        cw = ({"country": c[0]} if len(c) == 1 else {"country": {"$in": c}}) if c else None
        tw = [{t: True} for t in tags]
        tw = (tw[0] if len(tw) == 1 else {"$or": tw}) if tw else None
        plans = []
        if cw and tw:
            plans.append(({"$and": [cw, tw]}, "국가+품목 필터"))
        if cw:
            plans.append((cw, "국가 필터"))
        elif tw:
            plans.append((tw, "품목 필터"))
        plans.append((None, "필터 없음"))
        return plans

    # ------------------------------------------------------------ 추천·비교용 (대상별 별도 검색)
    def retrieve_products(self, question, product_ids, per=2):
        qvec = self.embedder.embed_query(question)
        docs = []
        for pid in product_ids:
            for d in self.query(qvec, {"product_id": pid}, per):
                d["filter"] = f"제품 필터({pid})"
                docs.append(d)
        return docs

    def retrieve_brand(self, question, brand_values, k=3):
        qvec = self.embedder.embed_query(question)
        where = {"brand": brand_values[0]} if len(brand_values) == 1 else {"brand": {"$in": list(brand_values)}}
        docs = self.query(qvec, where, k * 3)
        info = {"history": any(w in question for w in HISTORY_WORDS)}
        for d in docs:
            d["score"], d["filter"] = self.chunk_score(d, info), "비교 대상별 검색"
        return self.dedupe(sorted(docs, key=lambda d: -d["score"]))[:k]
