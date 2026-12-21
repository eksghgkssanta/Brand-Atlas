"""
3-2단계 (선택, API 키 필요): LLM 으로 브랜드별 '제품 카드' 만들기

위키백과 문서는 역사 서술이 대부분이고, "무엇을 잘 만드는지 / 대표 제품 / 특징"은 본문 곳곳에 흩어져 있다.
그래서 문서 전체를 LLM 에 주고 쇼핑객 관점의 항목으로 정리하게 한다. (전처리 단계의 '정보 추출')
  - 문서에 없는 내용은 쓰지 말라고 지시하고, 근거가 없으면 "정보 없음"으로 두게 한다 -> 환각 방지
  - 결과는 data/product_cards.json 에 캐시 (다시 실행하면 안 만든 브랜드만 이어서 만듦)
  - make_jsonl.py 가 이 파일을 읽어 '제품 카드' 청크를 추가한다

실행:  py -3.12 scripts/make_product_cards.py              (인지도 높은 순으로 전체)
       py -3.12 scripts/make_product_cards.py --limit 300  (상위 300개만, 비용 절약)
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = DATA / "product_cards.json"
load_dotenv(ROOT / ".env")

MODEL = os.environ.get("CARD_MODEL", os.environ.get("LLM_MODEL", "gpt-5.5"))
MAX_INPUT_CHARS = 7000

PROMPT = """아래는 패션 브랜드 '{name}'({country})의 위키백과 문서입니다.
해외여행에서 이 브랜드 제품을 살지 고민하는 한국인 소비자에게 필요한 정보만 뽑아 JSON 으로 정리하세요.

규칙:
- 반드시 문서에 적힌 내용만 쓰세요. 문서에 없으면 "정보 없음"이라고 쓰세요. 추측 금지.
- 역사(누가 언제 세웠는지)는 쓰지 마세요. 제품과 소비자 관점에 집중하세요.
- 모든 값은 한국어, 각 항목 1~2문장 이내.

JSON 키:
{{"대표품목": "주로 파는 품목 (예: 가죽 핸드백, 지갑)",
  "대표제품": "대표 제품·라인 이름과 한 줄 설명 (예: 르 플리아쥬 - 접이식 나일론 토트백)",
  "강점": "이 브랜드가 특히 잘 만드는 것, 알려진 장점",
  "소재특징": "주로 쓰는 소재, 디자인·로고·기술 특징",
  "가격대": "럭셔리/프리미엄/중저가 등 문서에서 알 수 있는 가격대",
  "추천대상": "어떤 사람·용도에 맞는지 (문서 근거가 있을 때만)",
  "대중성": "현지나 세계에서 얼마나 대중적·인기 있는지 (문서 근거가 있을 때만)"}}

[문서]
{text}"""


def article_text(b, articles):
    parts = []
    for lang, key in (("ko", "kowiki"), ("en", "enwiki")):
        t = articles[lang].get(b[key] or "", "")
        if t:
            parts.append(t)
    return "\n\n".join(parts)[:MAX_INPUT_CHARS]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("[오류] .env 에 OPENAI_API_KEY 가 없습니다.")
    client = OpenAI(base_url=os.environ.get("OPENAI_BASE_URL", "https://factchat-cloud.mindlogic.ai/v1/gateway"))

    brands = [b for b in json.loads((DATA / "brands_clean.json").read_text(encoding="utf-8"))
              if b["doc_type"] == "브랜드" and b["wikidata"]]
    articles = {lang: json.loads((DATA / f"cache_articles_{lang}.json").read_text(encoding="utf-8"))
                for lang in ("ko", "en")}
    pop = json.loads((DATA / "popularity.json").read_text(encoding="utf-8")) if (DATA / "popularity.json").exists() else {}
    cards = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}

    # 인지도 높은 브랜드부터 (언어판 수 기준)
    brands.sort(key=lambda b: -(pop.get(b["wikidata"], {}).get("langs") or 0))
    if args.limit:
        brands = brands[:args.limit]
    todo = [b for b in brands if b["wikidata"] not in cards and len(article_text(b, articles)) >= 300]
    print(f"제품 카드 만들 브랜드: {len(todo)}개 (모델 {MODEL})")

    used = 0
    for i, b in enumerate(todo, 1):
        name = b["name_ko"] or b["name_en"]
        prompt = PROMPT.format(name=name, country=b["country_ko"], text=article_text(b, articles))
        try:
            resp = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": prompt}],
                                                  response_format={"type": "json_object"})
            cards[b["wikidata"]] = json.loads(resp.choices[0].message.content)
            used += resp.usage.total_tokens if resp.usage else 0
        except Exception as e:
            print(f"  [실패] {name}: {e}")
            time.sleep(3)
            continue
        if i % 20 == 0 or i == len(todo):
            OUT.write_text(json.dumps(cards, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"  ...{i}/{len(todo)} (누적 토큰 {used:,})", flush=True)
    OUT.write_text(json.dumps(cards, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"완료: 카드 {len(cards)}개 -> {OUT.name}. 이제 make_jsonl.py -> build_db.py 를 다시 실행하세요.")


if __name__ == "__main__":
    main()
