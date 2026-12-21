"""
3단계: 위키백과 본문 -> 섹션 파싱 -> 청킹 -> 수업 JSONL 형식(page_content + metadata)

이 챗봇의 목적은 '브랜드 역사 설명'이 아니라 '여행지에서 무엇을 사면 좋은지'이므로,
소비자에게 필요한 정보(무엇을 잘 만드는지, 대표 제품, 소재·특징, 가격대, 대중성)를 중심으로 청크를 만든다.

브랜드 1개당 만드는 청크
  ① 소비자 카드  (프로필)   : 국가, 주력 품목, 가격대 포지션, 인지도(언어판 수, 현지 조회수 순위) -> 한국어 문장
  ② 제품 카드    (제품카드) : LLM 이 위키백과 본문을 읽고 정리한 대표 제품·강점·특징 (data/product_cards.json 이 있을 때)
  ③ 제품 특징    (제품특징) : 본문 전체에서 '대표 제품·잘 만드는 것·소재·품질'을 말하는 문장만 골라 모은 것
  ④ 본문 섹션    (개요/제품/기타/역사) : "섹션 1개 = 청크 1개", 길면 문단 경계에서 나눔
     - 역사 섹션은 문서당 최대 2개만 남긴다 (위키백과는 역사 비중이 너무 커서 그대로 두면 검색이 역사로 쏠림)
모든 청크 앞에는 "[브랜드 | 국가 | 품목 | 섹션]" 머리말을 붙여 어느 브랜드 이야기인지 검색에 잡히게 한다.

출력: data/jsonl/브랜드-{국가}.jsonl  (국가별 파일 1개, 한 줄 = 한 청크)

실행:  py -3.12 scripts/make_jsonl.py
"""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote

DATA = Path(__file__).resolve().parent.parent / "data"
OUT = DATA / "jsonl"

SKIP_SECTIONS = {
    "references", "see also", "external links", "further reading", "notes", "bibliography",
    "sources", "gallery", "citations", "footnotes", "notes and references", "literature",
    "각주", "같이 보기", "외부 링크", "참고 문헌", "참고문헌", "내용주", "출처", "갤러리", "각주 및 참고 문헌",
}
CHUNK_SIZE = 500                         # 기획서: 문단·문장 중심 500자, overlap 100자부터 테스트
OVERLAP = 100                            #   (--size 800 으로 바꿔 500 vs 800 비교 실험)
FEATURE_CHARS = {"en": 1100, "ko": 550}
MIN_CHARS = 60
MAX_CHUNKS_PER_ARTICLE = 10
MAX_HISTORY_CHUNKS = 2

TAG_KEYS = {"가방": "is_bag", "신발": "is_shoe", "의류": "is_clothing", "럭셔리": "is_luxury",
            "하이패션": "is_highfashion", "스포츠": "is_sports", "아웃도어": "is_outdoor"}
COUNTRY_LANG_NAME = {"프랑스": "프랑스어", "이탈리아": "이탈리아어", "대한민국": "한국어", "일본": "일본어",
                     "영국": "영어", "미국": "영어", "독일": "독일어", "스페인": "스페인어"}

# 위키백과 '럭셔리 브랜드' 분류에 섞여 들어온 패션이 아닌 항목(호텔·샴페인·옛 자동차 회사 등)을 거른다
NOISE = re.compile(r"hotel|resort|champagne|wine|winer|vineyard|cognac|distiller|whisk|brewer|beverage|food|"
                   r"restaurant|caf[eé]|pastry|automobile|car manufactur|cars introduced|vehicle|sports car|"
                   r"coachbuilder|motorcycle|bicycle|electronic|batter|airline|bank|cruise|shipping com|musical instrument|piano|"
                   r"호텔|자동차|와인", re.I)
FASHION = re.compile(r"cloth|shoe|footwear|bags|handbag|apparel|fashion|wear|jewel|watchmak|watch brand|eyewear|"
                     r"leather|textile|knit|hosiery|lingerie|의류|패션|신발|가방", re.I)


# 지주회사·그룹·유통·플랫폼처럼 '브랜드'라기보다 '회사'인 항목 (지도 카드·국가별 대표 브랜드에서 뺀다)
COMPANY = re.compile(r"holding compan|conglomerate|information technology|internet propert|online retailer|e-commerce|"
                     r"stadium|organization|diamond|mining|chemical|department store|"
                     r"지주회사|복합 기업|건설 기업|무역회사|화학 기업|IT 기업|백화점", re.I)


# 위키 분류만으로는 못 거르는 '브랜드가 아닌 것'을 이름으로 직접 제외한다 (국가별 대표 브랜드·지도·첫 화면 카드에서 빠짐)
#  - 신문·잡지·영화·출판사, 유통사·쇼핑몰·편집숍, 의류 제조·지주 회사(OEM 포함), 패션이 아닌 업체
NOT_A_BRAND = {
    "Sephora", "데카트론", "Decathlon", "Le Parisien", "Les Echos", "Little black dress", "La Redoute", "Salomon Group", "Oniverse",
    "마크스 & 스펜서", "Marks & Spencer", "탑샵", "Topshop", "Next plc", "Ann Summers", "Tendam", "Camisería Burgos",
    "잘란도", "Zalando", "New Yorker", "KiK", "NKD", "Taschen", "Nymphenburg Porcelain Manufactory", "MCM Worldwide", "FALKE Group",
    "Sports Illustrated", "The Devil Wears Prada", "Gap Inc.", "Forever 21",
    "시마노", "Shimano", "산엑스", "San-X", "에네루프", "Eneloop", "시마무라", "Shimamura", "아다스트리아", "Adastria", "ABC-Mart",
    "United Arrows", "Beams", "Yoshida & Co., Ltd.", "Sanyo Shokai",
    "LF", "한세실업", "에프앤에프", "F&F", "신성통상", "영안모자", "형지글로벌", "형지I&C", "신원", "한섬", "인디에프", "기도산업",
    "좋은사람들", "에이유브랜즈", "Hansae",
}


def _norm_name(x):
    return re.sub(r"[^0-9a-z가-힣]", "", re.sub(r"\s*\(.*?\)", "", x or "").lower())     # 'LF (기업)' -> 'lf'


_NOT_A_BRAND = {_norm_name(x) for x in NOT_A_BRAND}


# 서비스에서 아예 뺄 브랜드(문서·목록·검색 모두). 논란 등으로 소개하기 부적절하다고 판단한 곳
BLOCKED = {"쌍방울", "쌍방울그룹"}


def is_blocked(b):
    return b.get("name_ko") in BLOCKED or b.get("name_en") in BLOCKED


def is_company(b):
    if _norm_name(b.get("name_en")) in _NOT_A_BRAND or _norm_name(b.get("name_ko")) in _NOT_A_BRAND:
        return True
    return bool(COMPANY.search(b.get("categories") or ""))


def is_fashion(b):
    cats = b.get("categories") or ""
    return not (NOISE.search(cats) and not FASHION.search(cats))


HEADING = re.compile(r"^(={2,6})\s*(.+?)\s*\1\s*$")

# ---------------------------------------------------------------- 섹션 종류 분류
PRODUCT_SEC = re.compile(r"product|collection|line|design|model|style|brand|range|item|footwear|bag|"
                         r"shoe|fashion|manufactur|production|craft|material|technolog|signature|"
                         r"제품|라인|디자인|특징|컬렉션|브랜드|상품|소재|기술|생산|품목", re.I)
HISTORY_SEC = re.compile(r"histor|origin|early|background|founding|establish|century|years|period|"
                         r"timeline|era|generation|revival|^\d{4}|역사|연혁|설립|창립|초기|시대|년대", re.I)


def section_type(title, is_lead):
    if is_lead:
        return "개요"
    if HISTORY_SEC.search(title):
        return "역사"
    if PRODUCT_SEC.search(title):
        return "제품"
    return "기타"


# ---------------------------------------------------------------- 제품 특징 문장 고르기
STRONG = re.compile(r"known for|best[- ]known|famous for|renowned|signature|iconic|flagship|best[- ]sell|"
                    r"bestseller|popular|speciali[sz]|hallmark|trademark (?:design|product)|"
                    r"대표|유명|주력|베스트셀러|인기|전문|상징|시그니처|히트", re.I)
PRODUCT = re.compile(r"\bbags?\b|handbag|wallet|purse|backpack|luggage|tote|shoes?\b|sneaker|boot|sandal|"
                     r"loafer|jacket|coat|shirt|jeans|denim|knit|sweater|dress|suit|leather|nylon|canvas|"
                     r"cotton|wool|cashmere|gore-tex|waterproof|lightweight|durable|comfort|quality|"
                     r"craftsmanship|handmade|hand-made|affordable|price|accessor|eyewear|watch|"
                     r"가방|핸드백|지갑|백팩|여행용|신발|운동화|구두|부츠|샌들|재킷|코트|셔츠|청바지|니트|"
                     r"가죽|나일론|캔버스|소재|방수|가벼운|내구|편안|품질|장인|수제|가격|합리적|액세서리|안경|시계", re.I)
OFF_TOPIC = re.compile(r"acquir|revenue|shares|stake|bankrupt|lawsuit|sued|ceo|chairman|stock|"
                       r"subsidiary|merger|investor|인수|매출|지분|소송|파산|대표이사|회장", re.I)


def split_sentences(text, lang):
    pat = r"(?<=다\.)\s+|(?<=[.!?])\s+" if lang == "ko" else r"(?<=[.!?])\s+(?=[A-Z\"'(])"
    return [s.strip() for s in re.split(pat, text) if s.strip()]


def feature_sentences(sections, lang):
    """본문 전체에서 '무엇을 잘 만드는지 / 대표 제품 / 소재·품질'을 말하는 문장을 점수로 골라 원래 순서대로 묶는다."""
    cands = []
    for _, _, paras in sections:
        for p in paras:
            for s in split_sentences(p, lang):
                if not (30 <= len(s) <= 450):
                    continue
                score = 2 * len(STRONG.findall(s)) + len(set(m.lower() for m in PRODUCT.findall(s)))
                score -= 2 * bool(OFF_TOPIC.search(s))
                if score >= 2:
                    cands.append((score, len(cands), s))
    picked, total = [], 0
    for score, order, s in sorted(cands, key=lambda x: (-x[0], x[1])):
        if total + len(s) > FEATURE_CHARS[lang]:
            continue
        picked.append((order, s))
        total += len(s) + 1
    return " ".join(s for _, s in sorted(picked))


# ---------------------------------------------------------------- 파싱·자르기
def parse_sections(text, lang):
    """'== 제목 ==' 으로 나눠 [(섹션제목, 섹션종류, 문단목록)] 반환. 하위 섹션은 상위에 합침."""
    raw, title, buf, first = [], ("개요" if lang == "ko" else "Overview"), [], True
    for line in text.splitlines():
        m = HEADING.match(line.strip())
        if m and len(m.group(1)) == 2:
            raw.append((title, first, buf))
            title, buf, first = m.group(2), [], False
        elif m:
            buf.append(f"<{m.group(2)}>")
        else:
            buf.append(line)
    raw.append((title, first, buf))

    result = []
    for title, is_lead, lines in raw:
        if title.strip().lower() in SKIP_SECTIONS:
            continue
        paras = [re.sub(r"\s+", " ", p).strip() for p in "\n".join(lines).split("\n")]
        paras = [p for p in paras if p and not re.fullmatch(r"<[^>]*>", p)]
        if len("\n".join(paras)) >= MIN_CHARS:
            result.append((title, section_type(title, is_lead), paras))
    return result


def split_window(paras, size, overlap):
    """문장 경계를 지키며 size 글자 안쪽으로 묶고, 다음 청크는 앞 청크의 마지막 문장들(overlap 글자 이내)로 시작한다.
    overlap 은 청크 경계에서 문맥이 끊기는 것을 막기 위한 것 (예: '그 가방은 ...' 의 '그'가 무엇인지)."""
    sents = []
    for p in paras:
        parts = [x.strip() for x in re.split(r"(?<=[.!?다])\s+", p) if x.strip()]
        for x in parts:                       # 한 문장이 size 보다 길면 글자 수로 자름
            sents += [x[i:i + size] for i in range(0, len(x), size)]
    chunks, cur, fresh = [], [], 0          # fresh = 이번 청크에 새로 들어간 문장 수
    for st in sents:
        if cur and sum(len(x) + 1 for x in cur) + len(st) > size:
            chunks.append(" ".join(cur))
            keep, total = [], 0
            for x in reversed(cur):           # 뒤에서부터 overlap 글자만큼 이어 붙이기
                if total + len(x) > overlap:
                    break
                keep.insert(0, x)
                total += len(x) + 1
            cur = keep or [cur[-1][-overlap:]]    # 마지막 문장이 overlap 보다 길면 그 끝부분만
            fresh = 0
        cur.append(st)
        fresh += 1
    if cur and fresh:
        chunks.append(" ".join(cur))
    return chunks


# ---------------------------------------------------------------- 메타데이터·카드
def positioning(tags):
    if "럭셔리" in tags:
        return "럭셔리(고가) 브랜드"
    if "하이패션" in tags:
        return "디자이너·하이패션 브랜드"
    if "스포츠" in tags or "아웃도어" in tags:
        return "스포츠·아웃도어 브랜드"
    return "대중(비럭셔리) 브랜드"


def base_meta(b, pop, rank):
    tags = [t for t in (b["tags"] or "").split("|") if t]
    p = pop.get(b["wikidata"] or "", {})
    meta = {
        "brand": b["name_en"] or b["name_ko"],
        "brand_ko": b["name_ko"] or "",
        "country": b["country_ko"],
        "country_en": b["country"],
        "founded": int(b["founded"]) if b["founded"] else 0,
        "tags": "|".join(tags),
        "position": positioning(tags),
        "is_mass": not ({"럭셔리", "하이패션"} & set(tags)),
        "langs": int(p.get("langs") or 0),
        "local_views": int(p.get("local_views") or 0),
        "pop_rank": rank,                          # 같은 나라 브랜드 중 현지 조회수 순위 (0 = 자료 없음)
        "wikidata": b["wikidata"] or "",
    }
    for t, key in TAG_KEYS.items():
        meta[key] = t in tags
    return meta


def display_name(meta):
    """'Longchamp (company)' -> 'Longchamp (롱샴)'"""
    en = re.sub(r"\s*\(.*?\)", "", meta["brand"]).strip()
    en = re.sub(r",?\s+(?:Inc\.?|Corporation|Corp\.?|Limited|plc)$", "", en)      # 'Nike, Inc.' -> 'Nike' (회사 꼬리표 제거)
    ko = re.sub(r"\s*\(.*?\)", "", meta["brand_ko"]).strip()
    return f"{en} ({ko})" if ko and ko != en else en


def header(meta, section):
    name = display_name(meta)
    tags = "·".join(meta["tags"].split("|")) if meta["tags"] else "패션"
    return f"[브랜드: {name} | 국가: {meta['country']} | 품목: {tags} | 섹션: {section}]"


def popularity_text(meta, n_country):
    parts = []
    if meta["langs"]:
        parts.append(f"위키백과 {meta['langs']}개 언어판에 문서가 있다")
    if meta["pop_rank"]:
        lang = COUNTRY_LANG_NAME[meta["country"]]
        parts.append(f"{lang} 위키백과 최근 60일 조회수 {meta['local_views']:,}회로 "
                     f"{meta['country']} 브랜드 {n_country}개 중 {meta['pop_rank']}위")
    return ("인지도: " + ", ".join(parts) + ".") if parts else ""


def consumer_card(b, meta, n_country):
    tags = meta["tags"].split("|") if meta["tags"] else []
    s = f"{display_name(meta)}은(는) {meta['country']}의 {meta['position']}이다."
    if tags:
        s += f" 주력 분야: {', '.join(tags)}."
    if meta["founded"]:
        s += f" {meta['founded']}년 설립."
    pop = popularity_text(meta, n_country)
    if pop:
        s += " " + pop
    cats = [c for c in (b.get("categories") or "").split("|")
            if re.search(r"brand|compan|manufactur|retail|wear|shoe|bag|fashion|luxury|clothing", c, re.I)]
    if cats:
        s += f" 분류: {', '.join(cats[:8])}."
    return s


def product_card_text(card):
    """LLM 이 만든 제품 카드(JSON) -> 문장"""
    labels = [("대표품목", "주력 품목"), ("대표제품", "대표 제품·라인"), ("강점", "잘 만드는 것·강점"),
              ("소재특징", "소재·디자인 특징"), ("가격대", "가격대"), ("추천대상", "이런 사람에게"),
              ("대중성", "대중성·인지도")]
    lines = []
    for key, label in labels:
        v = card.get(key)
        if isinstance(v, list):
            v = ", ".join(map(str, v))
        if v and str(v).strip() not in ("", "정보 없음", "없음"):
            lines.append(f"{label}: {v}")
    return "\n".join(lines)


def wiki_url(lang, title):
    return f"https://{lang}.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}"


def load_json(name):
    p = DATA / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def main():
    global CHUNK_SIZE, OVERLAP, OUT
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=CHUNK_SIZE)
    ap.add_argument("--overlap", type=int, default=OVERLAP)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    CHUNK_SIZE, OVERLAP, OUT = args.size, args.overlap, Path(args.out)
    print(f"청킹: {CHUNK_SIZE}자, overlap {OVERLAP}자 -> {OUT}")
    brands = [b for b in json.loads((DATA / "brands_clean.json").read_text(encoding="utf-8"))
              if b["doc_type"] == "브랜드"]
    n_all = len(brands)
    brands = [b for b in brands if is_fashion(b) and not is_blocked(b)]
    print(f"패션이 아닌 항목 제외: {n_all - len(brands)}개 -> 브랜드 {len(brands)}개")
    articles = {lang: load_json(f"cache_articles_{lang}.json") for lang in ("ko", "en")}
    pop = load_json("popularity.json")
    cards = load_json("product_cards.json")

    # 나라별 현지 조회수 순위
    by_c = defaultdict(list)
    for b in brands:
        v = pop.get(b["wikidata"] or "", {}).get("local_views") or 0
        if v:
            by_c[b["country"]].append((v, b["wikidata"]))
    rank = {q: i for lst in by_c.values() for i, (_, q) in enumerate(sorted(lst, reverse=True), 1)}
    n_country = Counter(b["country_ko"] for b in brands)

    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.jsonl"):
        old.unlink()

    out, stats, seen = defaultdict(list), Counter(), set()
    feats = {}                                  # 지도·카드용 제품 특징 요약 (한국어 우선)
    for b in brands:
        meta0 = base_meta(b, pop, rank.get(b["wikidata"], 0))
        slug = b["wikidata"] or re.sub(r"\W+", "_", meta0["brand"])
        if slug in seen:
            continue
        seen.add(slug)
        main_src = (("ko", b["kowiki"]) if b["kowiki"] else ("en", b["enwiki"]))
        recs = []

        def add(section, stype, lang, text, src_lang, src_title):
            recs.append({"page_content": header(meta0, section) + "\n" + text,
                         "metadata": {**meta0, "section": section, "section_type": stype, "lang": lang,
                                      "source": wiki_url(src_lang, src_title) if src_title else "",
                                      "source_title": src_title or ""}})
            stats[stype] += 1

        # ① 소비자 카드
        add("소비자 카드", "프로필", "ko", consumer_card(b, meta0, n_country[meta0["country"]]), *main_src)
        # ② LLM 제품 카드
        card = cards.get(slug)
        if card and product_card_text(card):
            add("제품 카드", "제품카드", "ko", product_card_text(card), *main_src)

        for lang, title in (("ko", b["kowiki"]), ("en", b["enwiki"])):
            text = articles[lang].get(title, "") if title else ""
            if not text:
                continue
            sections = parse_sections(text, lang)
            # ③ 제품 특징 문장 모음
            feat = feature_sentences(sections, lang)
            if len(feat) >= MIN_CHARS:
                add("제품 특징", "제품특징", lang, feat, lang, title)
                feats.setdefault(b["wikidata"] or slug, (lang, feat))
            # ④ 본문 섹션 (역사는 최대 2개)
            n, n_hist = 0, 0
            for sec_title, stype, paras in sections:
                parts = split_window(paras, CHUNK_SIZE, OVERLAP)
                for i, part in enumerate(parts, 1):
                    if n >= MAX_CHUNKS_PER_ARTICLE or (stype == "역사" and n_hist >= MAX_HISTORY_CHUNKS):
                        break
                    sec = sec_title if len(parts) == 1 else f"{sec_title} ({i}/{len(parts)})"
                    add(sec, stype, lang, part, lang, title)
                    n += 1
                    n_hist += stype == "역사"

        for i, r in enumerate(recs):
            out[meta0["country"]].append({"id": f"{slug}_{i:03d}", **r})
        stats["브랜드"] += 1

    for country, recs in out.items():
        with (OUT / f"브랜드-{country}.jsonl").open("w", encoding="utf-8") as f:
            for r in recs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"  브랜드-{country}.jsonl: {len(recs):,} chunks")
    # 지도·브랜드 탐색 화면용 브랜드 색인 (앱이 큰 원본 캐시 없이 동작하도록)
    cities = load_json("brand_cities.json")
    index = []
    for b in brands:
        m = base_meta(b, pop, rank.get(b["wikidata"], 0))
        cq = cities.get("brand_city", {}).get(b["wikidata"] or "", "")
        city = cities.get("cities", {}).get(cq, {})
        if city.get("country_qid") == cq:          # 본사 소재지에 도시 대신 나라가 적힌 경우(예: 미국)는 지도에서 뺀다
            city = {}
        index.append({**{k: m[k] for k in ("brand", "brand_ko", "country", "country_en", "founded", "tags",
                                          "position", "is_mass", "langs", "local_views", "pop_rank", "wikidata")},
                      "display": display_name(m),
                      "is_company": is_company(b),
                      "feature": feats.get(b["wikidata"], ("", ""))[1][:400],
                      "feature_lang": feats.get(b["wikidata"], ("", ""))[0],
                      "city_ko": city.get("name_ko") or city.get("name_en") or "", "city_en": city.get("name_en", ""),
                      "lat": city.get("lat"), "lon": city.get("lon"),
                      "source": wiki_url("ko", b["kowiki"]) if b["kowiki"] else wiki_url("en", b["enwiki"]) if b["enwiki"] else ""})
    (DATA / "brand_index.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    print(f"  brand_index.json: 브랜드 {len(index):,}개 (본사 도시 좌표 {sum(1 for x in index if x['lat'] is not None):,}개)")

    # 제품 레이어 근거 문서 (make_products.py 결과: 공식몰 제품 스펙 + 브랜드 공식몰 카드)
    prod = DATA / "product_docs.jsonl"
    if prod.exists():
        lines = [l for l in prod.read_text(encoding="utf-8").splitlines() if l.strip()]
        (OUT / "제품-공식자료.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        out["제품"] = lines
        print(f"  제품-공식자료.jsonl: {len(lines):,} chunks")
    total = sum(len(v) for v in out.values())
    print(f"완료: 브랜드 {stats.pop('브랜드'):,}개, 청크 {total:,}개")
    print("  섹션 종류별:", dict(stats.most_common()))


if __name__ == "__main__":
    main()
