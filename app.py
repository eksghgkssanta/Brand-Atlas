"""
Brand Atlas — Streamlit 화면

  01 Atlas       지도에서 도시를 가리키면 그 도시에 본사를 둔 브랜드가 나온다 (위키데이터 본사 + 위키백과 관심도)
  02 Brands      브랜드 설명·탐색 챗봇 (RAG)
  03 Product AI  자연어 질문 -> 조건 추출 -> 필터 + 고정 가중치 점수 -> 근거 기반 설명
  04 Compare     제품 2~3개 나란히 비교, 브랜드 비교 질문 (대상별 별도 검색)
  05 Sources     출처·수집일·근거 유형·미확인 항목

실행:  py -3.12 -m streamlit run app.py
API 키: 로컬은 .env 의 OPENAI_API_KEY, Streamlit Cloud 는 Settings > Secrets
"""

import csv
import html
import json
import math
import os
from collections import defaultdict
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

st.set_page_config(page_title="Brand Atlas", page_icon="🧭", layout="wide", initial_sidebar_state="collapsed")

try:                                   # Streamlit Cloud secrets -> 환경변수 (rag.py 가 같은 방식으로 읽음)
    for key in ("OPENAI_API_KEY", "LLM_MODEL", "OPENAI_BASE_URL"):
        if key in st.secrets and not os.environ.get(key):
            os.environ[key] = st.secrets[key]
except Exception:
    pass

import rank  # noqa: E402
from rag import BrandAtlas, verify_citations  # noqa: E402
from retrieve import popularity_score  # noqa: E402

E = html.escape
INK, BLUSH, CREAM, MAROON, MUTED, NIGHT = "#F2EEEA", "#0A0A0A", "#151515", "#E0475B", "#9A928C", "#151515"
FONT = "'Pretendard Variable',Pretendard,-apple-system,'Apple SD Gothic Neo','Malgun Gothic',sans-serif"
SERIF = FONT          # (이전 코드 호환용 이름) 글꼴은 Pretendard 하나로 통일 — SIL OFL 1.1, 상업적 사용 무료
LINE = "1px solid rgba(255,255,255,.14)"
GRID = "rgba(255,255,255,.09)"

# ====================================================================== 디자인 (CSS)
# 격자 레이아웃: 5칸 세로선 + 교차점 '+' 표시 + 대각선 한 줄, 강조색은 짙은 레드 하나, 섹션 번호(01/05) 라벨
st.markdown(f"""
<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css');
@import url('https://fonts.googleapis.com/css2?family=DotGothic16&display=swap');
html, body, .stMarkdown, p, li, label, input, textarea, button, td, th {{ font-family: {FONT}; color: {INK}; }}
.stApp {{ background-color: {BLUSH};
  background-image:
    linear-gradient(to right, {GRID} 1px, transparent 1px),
    url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20vw' height='240'%3E%3C/svg%3E");
  background-size: 20% 100%; background-attachment: fixed; }}
.stApp::before {{ content:""; position:fixed; inset:0; pointer-events:none; z-index:0;
  background: linear-gradient(to top right, transparent calc(50% - .5px), {GRID} 50%, transparent calc(50% + .5px)); }}
header[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer {{ visibility: hidden; }}
.block-container {{ padding: 1.4rem 3rem 2rem; max-width: 1440px; position: relative; z-index: 1; }}
h1, h2, h3 {{ font-family: {FONT} !important; font-weight: 700 !important; letter-spacing: -0.02em; }}
.ba-lede, .ba-big, .ba-city, .ba-row, .ba-card, .ba-small {{ word-break: keep-all; }}

/* 상단 라벨 줄 */
.ba-labels {{ display:flex; justify-content:space-between; font: 600 11px/1 {FONT}; letter-spacing:.08em; color:{MUTED};
  border-bottom: {LINE}; padding: 0 2px 10px; }}
.ba-labels span:first-child::before {{ content:"■ "; color:{MAROON}; }}

/* 히어로: 왼쪽 큰 워드마크, 오른쪽 섹션 목록 */
.ba-hero {{ display:grid; grid-template-columns: 3fr 2fr; border-bottom: {LINE}; position: relative; }}
.ba-hero > div {{ padding: 30px 4px 30px 2px; }}
.ba-hero .right {{ border-left: {LINE}; padding-left: 28px; display:flex; flex-direction:column; justify-content:flex-end; }}
.ba-cross {{ position:absolute; font: 300 18px/1 {FONT}; color:{MAROON}; opacity:.55; }}
.ba-wordmark {{ font: 800 clamp(64px, 10.5vw, 168px)/.88 {FONT}; letter-spacing:-0.055em; margin: 10px 0 18px -4px; color:{INK}; }}
.ba-wordmark em {{ font-style: normal; color:{MAROON}; }}
.ba-lede {{ font: 600 clamp(20px, 2.1vw, 30px)/1.4 {FONT}; letter-spacing:-0.02em; margin: 0; max-width: 680px; }}
.ba-lede em, .ba-big em {{ font-style: normal; color:{MAROON}; }}
.ba-sub {{ font: 400 14px/1.7 {FONT}; color:{MUTED}; margin-top: 14px; max-width: 620px; }}
.ba-links a, .ba-links div {{ display:flex; justify-content:space-between; font: 600 15px/1 {FONT}; padding: 13px 0;
  border-bottom: {LINE}; color:{INK}; text-decoration:none; }}
.ba-links div span:last-child {{ color:{MAROON}; }}
.ba-links .idx {{ color:{MUTED}; font-weight:500; margin-right: 14px; font-size:12px; }}

.ba-kicker {{ font: 700 12px {FONT}; letter-spacing:.06em; color: {MAROON}; }}
.ba-kicker::before {{ content:"■ "; }}
.ba-big {{ font: 700 clamp(26px, 2.8vw, 40px)/1.3 {FONT}; letter-spacing:-0.03em; margin: 8px 0 18px; }}
.ba-small {{ font-size: 13.5px; color: {MUTED}; line-height:1.7; }}
.ba-rule {{ border:0; border-top: {LINE}; margin: 30px 0; }}

/* 탭 = 번호 내비게이션 */
.stTabs [role="tablist"] {{ gap:0 !important; border-bottom: {LINE}; display:flex !important; width:100%; }}
.stTabs [role="tab"] {{ flex: 1 1 0 !important; min-width:0; background: transparent;
  padding: 16px 4px 14px; justify-content:flex-start; border-left: {LINE}; margin:0 !important; }}
.stTabs [role="tab"]:first-of-type {{ border-left: 0; }}
.stTabs [role="tab"][aria-selected="true"] {{ box-shadow: inset 0 -2px 0 {MAROON}; }}
.stTabs [role="tab"]:hover {{ background: rgba(142,27,44,.05); }}
.stTabs [role="tab"] p {{ font: 700 15px {FONT}; letter-spacing:-0.01em; padding-left: 10px; }}
.stTabs [aria-selected="true"] p {{ color: {MAROON}; }}
.stTabs [data-baseweb="tab-highlight"] {{ background: {MAROON}; height: 2px; }}
.stTabs [data-baseweb="tab-border"] {{ display:none; }}

/* 검정 섹션 (도시 목록) */
.ba-night {{ background: {NIGHT}; border: {LINE}; padding: 44px 44px 36px; margin: 8px 0 18px; }}
.ba-night, .ba-night * {{ color: #F4EEE8; }}
.ba-night .ba-kicker {{ color: #E8A0AA; }}
.ba-night .ba-small {{ color: #B9ADA5; }}
.ba-city {{ font: 800 clamp(44px, 6vw, 92px)/1 {FONT}; letter-spacing:-0.05em; margin: 10px 0 8px; }}
.ba-list {{ margin-top: 22px; border-top: 1px solid rgba(244,238,232,.2); }}
.ba-row {{ border-bottom: 1px solid rgba(244,238,232,.2); padding: 15px 0 13px; }}
.ba-row .top {{ display:flex; align-items:baseline; gap:18px; }}
.ba-row .no {{ font: 600 12px {FONT}; color:#E8A0AA !important; min-width:28px; }}
.ba-row .name {{ font: 700 24px/1.2 {FONT}; letter-spacing:-0.02em; flex:1; transition: transform .3s ease; }}
.ba-row .meta {{ font: 500 12px/1.5 {FONT}; opacity:.75; text-align:right; }}
.ba-row .reveal {{ max-height:0; overflow:hidden; opacity:0; transition: max-height .4s ease, opacity .3s ease; }}
.ba-row:hover .reveal {{ max-height: 300px; opacity:1; }}
.ba-row:hover .name {{ transform: translateX(8px); color:{MAROON} !important; }}
.ba-row .reveal p {{ font-size: 14px; line-height:1.75; margin: 10px 0 0 46px; max-width: 820px; opacity:.9; }}
.ba-chip {{ display:inline-block; font: 600 12px {FONT}; border:1px solid currentColor; padding:3px 9px; margin:6px 6px 0 0; opacity:.85; }}
.ba-unk {{ color: {MAROON}; border-color: {MAROON}; }}

/* 카드 */
.ba-card {{ background: {CREAM}; border: {LINE}; padding: 22px 24px 18px; margin-bottom: 14px; }}
.ba-card .head {{ display:flex; justify-content:space-between; font: 700 12px {FONT}; color:{MUTED}; }}
.ba-card .head span:first-child {{ color:{MAROON}; }}
.ba-card .head span:first-child::before {{ content:"■ "; }}
.ba-card .title {{ font: 700 26px/1.25 {FONT}; letter-spacing:-0.03em; margin: 12px 0 4px; }}
.ba-card .score {{ font: 800 60px/.9 {FONT}; letter-spacing:-0.04em; color: {MAROON}; }}
.ba-bar {{ display:grid; grid-template-columns: 140px 1fr 70px; gap:10px; align-items:center; font-size:13px; margin:6px 0; }}
.ba-bar .track {{ height:4px; background: rgba(255,255,255,.12); position:relative; }}
.ba-bar .fill {{ position:absolute; left:0; top:0; bottom:0; background: {INK}; }}
.ba-bar .u {{ color: {MAROON}; font-weight:600; }}
.ba-foot {{ background: #000; border-top: {LINE}; padding: 40px 44px 26px; margin-top: 44px; }}
.ba-foot, .ba-foot * {{ color: #F4EEE8; }}
.ba-foot .ba-labels {{ border-color: rgba(244,238,232,.2); color:#B9ADA5; }}
.ba-foot .ba-wordmark {{ font-size: clamp(54px, 9vw, 140px); }}
.ba-table td, .ba-table th {{ padding: 10px 12px; border-top: {LINE}; font-size: 14px; text-align:left; vertical-align: top; }}
.ba-table th {{ font: 700 19px/1.3 {FONT}; border-top: 0; }}
.ba-table td.ba-kicker::before {{ content:""; }}

.stTextInput input, .stTextArea textarea {{ background: {CREAM}; color:{INK}; border-radius:0; font-size: 15px; }}
.stButton button, .stFormSubmitButton button {{ border-radius:0; background:#FFFFFF; color:#0A0A0A; border:0; padding: 10px 18px; }}
.stButton button p, .stFormSubmitButton button p {{ color:#0A0A0A; font: 600 13.5px {FONT}; }}
.stButton button:hover, .stFormSubmitButton button:hover {{ background:{MAROON}; }}
.stButton button:hover p, .stFormSubmitButton button:hover p {{ color:#FFFFFF; }}
div[data-testid="stExpander"] {{ border: {LINE}; border-radius:0; background: {CREAM}; }}
/* 첫 화면 카드·LP 는 iframe(landing) 안에서 그린다. 여기서는 그 카드를 누르면 눌리는 숨은 버튼만 감춘다 */
[class*="st-key-go_"] {{ position:absolute !important; left:-9999px; width:1px; height:1px; overflow:hidden; opacity:0; }}
.ba-show {{ background:#000; border-bottom: {LINE}; margin: 0 -3rem 34px; padding: 60px 3rem 70px; text-align:center; }}
.ba-show, .ba-show * {{ color:#F4EEE8; }}
.ba-show .pix {{ font: 400 clamp(44px, 6vw, 84px)/1 'DotGothic16', monospace; letter-spacing:.06em; }}
.ba-show .tagrow {{ margin: 18px 0 40px; }}
.ba-show .tagrow span {{ color:#B9ADA5; }}
.ba-show .en {{ font: 700 clamp(30px, 3.8vw, 54px)/1.15 {FONT}; letter-spacing:-0.04em; max-width: 1000px; margin: 0 auto; }}
.ba-show .ko {{ font: 500 17px/1.8 {FONT}; margin-top: 26px; color:#D9CEC6; }}
</style>
""", unsafe_allow_html=True)


# ====================================================================== 데이터
@st.cache_resource(show_spinner="임베딩 모델과 벡터 DB를 불러오는 중… (처음 한 번만)")
def load_atlas():
    return BrandAtlas()


@st.cache_data
def load_index():
    return json.loads((DATA / "brand_index.json").read_text(encoding="utf-8"))


@st.cache_data
def load_sources():
    with (DATA / "sources.csv").open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


@st.cache_data
def load_brand_meta():
    rows = [json.loads(line) for line in (DATA / "brands_atlas.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    return {b["brand_id"]: b for b in rows}


atlas = load_atlas()
INDEX = load_index()
PRODUCTS = atlas.products
SOURCE_URL = {s["source_id"]: s["url"] for s in load_sources()}
BRAND_META = load_brand_meta()
LLM_READY = atlas.llm is not None


def show_html(src, height):
    """새 버전은 st.iframe, 오래된 버전은 components.html (둘 다 같은 출처 iframe 이라 부모 버튼 클릭이 된다)"""
    if hasattr(st, "iframe"):
        return st.iframe(src, height=height)
    import streamlit.components.v1 as components
    return components.html(src, height=height)


# ====================================================================== 공통 조각
def labels(*items):
    return "<div class='ba-labels'>" + "".join(f"<span>{E(x)}</span>" for x in items) + "</div>"


def evidence(docs, citations=None):
    cited = set((citations or {}).get("cited", []))
    with st.expander(f"근거 문서 {len(docs)}건" + ("  (● = 답변에 인용됨)" if citations else "")):
        for i, d in enumerate(docs, 1):
            m = d["metadata"]
            kind = {"manufacturer_claim": "제조사 공식몰 표기", "manufacturer_official": "공식몰 정보"}.get(m.get("source_type"), "위키백과")
            st.markdown(f"**{'● ' if i in cited else ''}[D{i}] {E(m.get('brand', ''))}** · {E(m.get('section', ''))} · {kind} · "
                        f"[원문]({m.get('source', '')})  \n<span class='ba-small'>관련도 "
                        f"{'높음' if d['distance'] <= .12 else '보통' if d['distance'] <= .165 else '낮음'}{' · 수집일 ' + m['retrieved_at'] if m.get('retrieved_at') else ''}</span>",
                        unsafe_allow_html=True)
            st.caption(d["content"].split("\n", 1)[-1][:420])
        if citations and citations.get("invalid"):
            st.error(f"검색되지 않은 문서 번호를 인용했습니다: {citations['invalid']} → 해당 문장은 근거가 없습니다.")


def show_answer(out):
    if out.get("refused"):
        st.warning(out["answer"])
        st.caption("검색된 가장 가까운 문서도 기준 거리(0.165)보다 멀어서 LLM 을 호출하지 않았습니다.")
    elif out.get("answer"):
        with st.container(border=False):
            st.markdown(out["answer"])
        c = out.get("citations") or {}
        if c.get("invalid"):
            st.caption(f"인용 검증: 검색되지 않은 문서 번호 {c['invalid']} 를 인용해서 본문에서 '근거 없음'으로 바꿨습니다.")
        elif not c.get("cited"):
            st.caption("인용 검증: 이 답변에는 근거 문서 인용([D번호])이 없습니다 — 아래 근거 문서를 직접 확인하세요.")
        else:
            st.caption(f"인용 검증: 인용 {len(c['cited'])}건 모두 실제 검색 문서와 일치")
        if out.get("unsupported_numbers"):
            st.caption("숫자 검증: 근거 문서에서 찾지 못한 숫자 " + ", ".join(out["unsupported_numbers"][:6]) + " — 직접 확인이 필요합니다.")
    else:
        st.info("LLM API 키가 없어 문장 답변 없이 검색·계산 결과만 보여 드립니다. (.env 또는 Streamlit Secrets 의 OPENAI_API_KEY)")


# ====================================================================== 머리말
# ---------------------------------------------------------------- 첫 화면 (검정 바탕 + 3D LP 위를 함께 도는 카드 + 파고)
TILE_COLORS = [("#141110", "#F4EEE8"), ("#8E1B2C", "#F4EEE8"), ("#DDD0C4", "#1F1A17"), ("#F4EEE8", "#1F1A17"),
               ("#2B2522", "#F4EEE8"), ("#B8A595", "#1F1A17"), ("#8E1B2C", "#F4EEE8"), ("#141110", "#F4EEE8")]
COUNTRY_CODE = {"프랑스": "FR", "이탈리아": "IT", "영국": "UK", "스페인": "ES", "독일": "DE", "미국": "US", "일본": "JP", "대한민국": "KR"}

# 카드를 누르면 iframe 의 JS 가 아래 숨은 버튼(go:FR …)을 눌러 Streamlit 을 다시 실행한다 -> 그 나라 브랜드 목록이 열린다
for _country, _code in COUNTRY_CODE.items():
    if st.button(f"go:{_code}", key=f"go_{_code}"):
        st.session_state["pick_country"] = _country

LANDING_HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css');
*{box-sizing:border-box;margin:0;padding:0}
body{background:#000;color:#F2EEEA;font-family:'Pretendard Variable',Pretendard,'Malgun Gothic',sans-serif;overflow:hidden}
.tag{text-align:center;font:500 12px 'Pretendard Variable',Pretendard,sans-serif;color:#9A928C;padding-top:30px;letter-spacing:.06em}
h1{text-align:center;font-weight:800;font-size:clamp(30px,4.2vw,58px);line-height:1.18;letter-spacing:-.045em;margin-top:20px;color:#fff}
.scene{position:relative;height:600px;margin-top:6px}
canvas{position:absolute;left:0;top:0;width:100%;height:100%}
svg.lead{position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none;overflow:visible}
.pin{position:absolute;left:0;top:0;width:0;height:0}
.tile{position:absolute;left:0;top:0;cursor:pointer;will-change:transform,opacity}
.face{position:relative;width:112px;border-radius:10px;padding:9px 11px 9px;border:1px solid rgba(255,255,255,.22);
  box-shadow:0 14px 30px rgba(0,0,0,.6);transition:transform .35s cubic-bezier(.2,.8,.2,1),box-shadow .3s}
.tile:hover{z-index:9}
.tile:hover .face{transform:translateY(-14px);box-shadow:0 0 0 2px #E0475B,0 24px 44px rgba(0,0,0,.75)}
.op{font:600 9px 'Pretendard Variable',sans-serif;letter-spacing:.14em;opacity:.6}
.code{font:800 26px/1 'Pretendard Variable',sans-serif;letter-spacing:-.04em;margin-top:2px}
.cn{font:600 11.5px 'Pretendard Variable',sans-serif;opacity:.78;margin-top:3px}
.bn{max-height:0;overflow:hidden;opacity:0;font:600 11.5px/1.55 'Pretendard Variable',sans-serif;transition:max-height .35s,opacity .3s,margin .3s}
.bn div{border-top:1px solid currentColor;padding-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tile:hover .bn{max-height:80px;opacity:.95;margin-top:8px}
.foot{text-align:center;font:600 10px 'Pretendard Variable',sans-serif;letter-spacing:.14em;color:#9A928C;padding-top:6px}
</style></head><body>
<div class="tag">( COUNTRY ——— BRAND )</div>
<h1>어디로 떠나든,<br>그 나라 브랜드를 알 수 있도록.</h1>
<div class="scene" id="scene"><canvas id="cv"></canvas><svg class="lead" id="lead"></svg></div>
<div class="foot">카드를 누르면 그 나라 브랜드 목록</div>
<script>
const DATA = __DATA__;
const LAND = __LAND__;
const HL = __HL__;
// 나라 대표 위치(위도, 경도)와 카드가 핀에서 떨어질 방향(px) — 유럽은 가까워서 부채꼴로 벌림
const GEO = {FR:[46.6,2.4,-108,18], IT:[42.4,12.6,86,64], UK:[54.0,-2.5,-92,-58], ES:[40.0,-3.7,-92,96], DE:[51.0,10.4,84,-40], US:[39.5,-98,-30,-92], JP:[36.0,138,92,24], KR:[36.5,127.8,-96,-34]};
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const scene = document.getElementById('scene'), cv = document.getElementById('cv'), lead = document.getElementById('lead');
const ctx = cv.getContext('2d');
const D2R = Math.PI / 180, TILT = 22 * D2R, SIN_T = Math.sin(TILT), COS_T = Math.cos(TILT);
let W = 0, H = 0, R = 0, CX = 0, CY = 0;
function resize() {
  const dpr = window.devicePixelRatio || 1;
  W = scene.clientWidth; H = scene.clientHeight; R = Math.min(H * .43, W * .3); CX = W / 2; CY = H * .5;
  cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
resize(); window.addEventListener('resize', resize);

// 경위도 -> 화면 좌표. centerLon 이 화면 가운데에 오게 돌리고, 북반구가 보이도록 TILT 만큼 기울임. z>0 이면 앞면.
function proj(lat, lon, c) {
  const la = lat * D2R, lo = (lon - c) * D2R, cl = Math.cos(la);
  const x = cl * Math.sin(lo), y = Math.sin(la), z = cl * Math.cos(lo);
  const y2 = y * COS_T - z * SIN_T, z2 = y * SIN_T + z * COS_T;
  return [CX + R * x, CY - R * y2, z2];
}
function ringPath(ring, c) {                               // 뒷면 점은 지구 가장자리로 붙여서 면이 찢어지지 않게
  let any = false; const pts = [];
  for (const [lo, la] of ring) {
    let [x, y, z] = proj(la, lo, c);
    if (z >= 0) any = true;
    else { const dx = x - CX, dy = y - CY, d = Math.hypot(dx, dy) || 1; x = CX + dx / d * R; y = CY + dy / d * R; }
    pts.push([x, y]);
  }
  if (!any) return false;
  ctx.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
  ctx.closePath(); return true;
}
function line(pts) {                                        // 앞면 구간만 선으로
  ctx.beginPath(); let pen = false;
  for (const [x, y, z] of pts) { if (z > 0) { pen ? ctx.lineTo(x, y) : ctx.moveTo(x, y); pen = true; } else pen = false; }
  ctx.stroke();
}
function draw(c) {
  ctx.clearRect(0, 0, W, H);
  const glow = ctx.createRadialGradient(CX, CY, R * .95, CX, CY, R * 1.28);       // 바깥 은은한 빛
  glow.addColorStop(0, 'rgba(224,71,91,.18)'); glow.addColorStop(1, 'rgba(224,71,91,0)');
  ctx.fillStyle = glow; ctx.beginPath(); ctx.arc(CX, CY, R * 1.28, 0, 7); ctx.fill();
  const sea = ctx.createRadialGradient(CX - R * .35, CY - R * .4, R * .1, CX, CY, R);   // 바다
  sea.addColorStop(0, '#1d2a38'); sea.addColorStop(1, '#080c11');
  ctx.fillStyle = sea; ctx.beginPath(); ctx.arc(CX, CY, R, 0, 7); ctx.fill();
  ctx.save(); ctx.beginPath(); ctx.arc(CX, CY, R, 0, 7); ctx.clip();
  ctx.strokeStyle = 'rgba(255,255,255,.09)'; ctx.lineWidth = 1;                    // 위경도선
  for (let lo = -180; lo < 180; lo += 30) { const p = []; for (let la = -90; la <= 90; la += 3) p.push(proj(la, lo, c)); line(p); }
  for (let la = -60; la <= 60; la += 30) { const p = []; for (let lo = -180; lo <= 180; lo += 3) p.push(proj(la, lo, c)); line(p); }
  ctx.fillStyle = '#4a505a';                                                         // 육지
  for (const ring of LAND) { ctx.beginPath(); if (ringPath(ring, c)) ctx.fill(); }
  ctx.fillStyle = 'rgba(224,71,91,.88)'; ctx.strokeStyle = 'rgba(255,255,255,.55)'; ctx.lineWidth = .8;   // 8개 나라 강조
  for (const code in HL) for (const ring of HL[code]) { ctx.beginPath(); if (ringPath(ring, c)) { ctx.fill(); ctx.stroke(); } }
  const shade = ctx.createRadialGradient(CX - R * .3, CY - R * .35, R * .3, CX, CY, R * 1.02);   // 입체감: 가장자리를 어둡게
  shade.addColorStop(0, 'rgba(0,0,0,0)'); shade.addColorStop(1, 'rgba(0,0,0,.5)');
  ctx.fillStyle = shade; ctx.fillRect(CX - R, CY - R, R * 2, R * 2);
  ctx.restore();
  ctx.strokeStyle = 'rgba(255,255,255,.28)'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(CX, CY, R, 0, 7); ctx.stroke();
}

const tiles = [];
DATA.forEach((d, i) => {
  const t = document.createElement('div'); t.className = 'tile';
  t.innerHTML = `<div class="face" style="background:${d.bg};color:${d.fg}"><div class="op">Op. ${String(i + 1).padStart(2, '0')}</div>` +
    `<div class="code">${esc(d.code)}</div><div class="cn">${esc(d.country)}</div>` +
    `<div class="bn">${d.names.map(n => `<div>${esc(n)}</div>`).join('')}</div></div>`;
  t.addEventListener('click', () => {                    // 부모 Streamlit 의 숨은 버튼을 눌러 나라 선택
    try {
      const doc = window.parent.document;
      const b = [...doc.querySelectorAll('button')].find(x => x.innerText.trim() === 'go:' + d.code);
      if (b) { b.click(); setTimeout(() => { const e = doc.querySelector('.ba-pick'); if (e) e.scrollIntoView({behavior: 'smooth', block: 'start'}); }, 900); }
    } catch (e) {}
  });
  scene.appendChild(t);
  const ln = document.createElementNS('http://www.w3.org/2000/svg', 'line'); ln.setAttribute('stroke', 'rgba(255,255,255,.55)'); ln.setAttribute('stroke-width', '1');
  const dot = document.createElementNS('http://www.w3.org/2000/svg', 'circle'); dot.setAttribute('r', '4.5'); dot.setAttribute('fill', '#fff'); dot.setAttribute('stroke', '#E0475B'); dot.setAttribute('stroke-width', '2');
  lead.appendChild(ln); lead.appendChild(dot);
  tiles.push({el: t, ln, dot, g: GEO[d.code]});
});

const START = 8, SPEED = 5;            // 시작은 유럽이 앞, 초당 5도(약 72초에 한 바퀴)
const t0 = performance.now();
function frame(now) {
  const t = now - t0, e = Math.min(t / 2200, 1), ease = 1 - Math.pow(1 - e, 3);
  const c = START + SPEED * t / 1000 - 720 * (1 - ease);        // 처음 2초는 빠르게 돌다 멈추듯 안착
  draw(c);
  for (const o of tiles) {
    const [la, lo, dx, dy] = o.g, [x, y, z] = proj(la, lo, c);
    const vis = Math.max(0, Math.min(1, (z - .12) / .28));
    o.el.style.opacity = vis; o.el.style.pointerEvents = vis > .5 ? 'auto' : 'none';
    const tx = x + dx, ty = y + dy;
    o.el.style.transform = `translate(${tx - 56}px,${ty - 28}px)`;
    o.ln.setAttribute('x1', x); o.ln.setAttribute('y1', y); o.ln.setAttribute('x2', tx); o.ln.setAttribute('y2', ty);
    o.dot.setAttribute('cx', x); o.dot.setAttribute('cy', y);
    o.ln.style.opacity = o.dot.style.opacity = vis;
  }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
</script></body></html>"""

_landing = []
for _i, (_country, _code) in enumerate(COUNTRY_CODE.items()):
    _top = sorted((b for b in INDEX if b["country"] == _country and not b.get("is_company")),
                  key=lambda b: -popularity_score(b))[:3]
    _landing.append({"code": _code, "country": _country, "bg": TILE_COLORS[_i][0], "fg": TILE_COLORS[_i][1],
                     "names": [b["display"].split(" (")[0] for b in _top]})
_land = Path(__file__).resolve().parent / "data"
_html = (LANDING_HTML.replace("__DATA__", json.dumps(_landing, ensure_ascii=False))
         .replace("__LAND__", (_land / "world_land_110m.json").read_text(encoding="utf-8"))
         .replace("__HL__", (_land / "world_highlight_110m.json").read_text(encoding="utf-8")))
show_html(_html, 860)
st.markdown("""<div class='ba-show'>
<div class='pix'>BRAND INDEX</div>
<div class='tagrow'><span>Brand Atlas</span> &nbsp;·&nbsp; <span>( 2026 - )</span> &nbsp;·&nbsp; <span>아래 탭에서 시작하세요</span></div>
<div class='en'>Brand Atlas finds what each brand makes well — with evidence, not ads.</div>
<div class='ko'>위키백과와 공식몰 정보를 검색해, 근거와 함께 답합니다.</div>
</div>""", unsafe_allow_html=True)

# ---------------------------------------------------------------- 카드를 눌렀을 때: 그 나라 브랜드 목록
_pick = st.session_state.get("pick_country")
if _pick:
    _brands = sorted((b for b in INDEX if b["country"] == _pick and not b.get("is_company")), key=lambda b: -popularity_score(b))
    _rows = []
    for _n, b in enumerate(_brands[:20], 1):
        _chips = "".join(f"<span class='ba-chip'>{E(t)}</span>" for t in b["tags"].split("|") if t)
        _feat = (E(b["feature"][:330]) + ("…" if len(b["feature"]) > 330 else "")) if b["feature"] else "수집된 문서에 제품 특징 문장이 없습니다."
        _rows.append(f"<div class='ba-row'><div class='top'><span class='no'>{_n:02d}</span><span class='name'>{E(b['display'])}</span>"
                     f"<span class='meta'>{E(b['position'].split('(')[0].replace(' 브랜드', '').strip())}</span></div>"
                     f"<div class='reveal'><p>{_feat}<br>{_chips} <a href='{E(b['source'])}' target='_blank' "
                     f"style='font-size:11px;letter-spacing:.15em'>WIKIPEDIA ↗</a></p></div></div>")
    st.markdown(f"<div class='ba-night ba-pick'><div class='ba-kicker'>Country · 이름을 가리키면 제품 특징이 펼쳐집니다</div>"
                f"<div class='ba-city'>{E(_pick)}</div><div class='ba-small'>브랜드 {len(_brands)}개 중 조회수 상위 {min(20, len(_brands))}개</div>"
                f"<div class='ba-list'>{''.join(_rows)}</div></div>", unsafe_allow_html=True)
    if st.button("닫기", key="close_pick"):
        st.session_state["pick_country"] = None
        st.rerun()

tab_atlas, tab_brand, tab_prod, tab_cmp, tab_src = st.tabs(
    ["01  Atlas 지도", "02  브랜드 질문", "03  가방 추천", "04  비교", "05  출처"])

# ====================================================================== 01 ATLAS
REGIONS = {
    "전체": dict(projection_scale=1.0, center=dict(lat=28, lon=10)),
    "유럽": dict(projection_scale=4.2, center=dict(lat=47.5, lon=6)),
    "동아시아": dict(projection_scale=4.6, center=dict(lat=35, lon=131)),
    "미주": dict(projection_scale=2.6, center=dict(lat=39, lon=-96)),
}
TAGS = ["전체", "가방", "신발", "의류", "아웃도어", "스포츠", "럭셔리"]


def keep(b, tag, mass_only):
    return not b.get("is_company") and (tag == "전체" or tag in b["tags"].split("|")) and (not mass_only or b["is_mass"])


@st.cache_data
def city_anchor():
    """구·동 단위 본사(예: 강남구)를 30km 안의 가장 큰 도시(서울)로 합친다"""
    size = defaultdict(int)
    pos = {}
    for b in INDEX:
        if b["lat"] is not None:
            key = (b["city_ko"] or b["city_en"], b["city_en"])
            size[key] += 1
            pos[key] = (b["lat"], b["lon"])
    anchor = {}
    for key, (lat, lon) in pos.items():
        near = [k for k, (la, lo) in pos.items()
                if math.hypot(la - lat, (lo - lon) * math.cos(math.radians(lat))) < 0.27 and size[k] > size[key]]
        best = max(near, key=lambda k: size[k]) if near else key
        anchor[key] = (*best, *pos[best])
    return anchor


def city_groups(tag, mass_only):
    anchor = city_anchor()
    groups = defaultdict(list)
    for b in INDEX:
        if b["lat"] is not None and keep(b, tag, mass_only):
            a = anchor[(b["city_ko"] or b["city_en"], b["city_en"])]
            groups[(a[0], a[1], round(a[2], 2), round(a[3], 2))].append(b)
    for brands in groups.values():
        brands.sort(key=lambda b: -popularity_score(b))
    return groups


def short_pos(b):
    return b["position"].split("(")[0].replace(" 브랜드", "").strip()


with tab_atlas:
    st.markdown("<div class='ba-kicker'>Atlas · 도시를 가리키면</div>"
                "<div class='ba-big'>어느 <em>도시</em>에 가면, 어떤 <em>브랜드</em>를 만날 수 있을까</div>", unsafe_allow_html=True)
    c1, c2 = st.columns([1.2, 1.8])
    region = c1.radio("지역", list(REGIONS), horizontal=True, label_visibility="collapsed")
    tag = c2.radio("품목", TAGS, horizontal=True, label_visibility="collapsed")
    mass_only = False

    groups = city_groups(tag, mass_only)
    keys = sorted(groups, key=lambda k: -len(groups[k]))
    hover = []
    for k in keys:
        lines = "<br>".join(f"{i}. {E(b['display'])} <span style='color:{MUTED}'>· {E(short_pos(b))}</span>"
                            for i, b in enumerate(groups[k][:5], 1))
        hover.append(f"<span style='font-size:20px'>{E(k[0])}</span><br><span style='color:{MUTED}'>브랜드 {len(groups[k])}개 · 조회수 순</span>"
                     f"<br><br>{lines}")
    fig = go.Figure(go.Scattergeo(
        lat=[k[2] for k in keys], lon=[k[3] for k in keys], text=[k[0] if len(groups[k]) >= (25 if region == "전체" else 6) else "" for k in keys],
        customdata=list(range(len(keys))), hovertext=hover, hoverinfo="text", mode="markers+text", textposition="top center",
        textfont=dict(family="Pretendard, Malgun Gothic, sans-serif", size=14, color=INK),
        marker=dict(size=[7 + 6 * math.sqrt(len(groups[k])) for k in keys],
                    color=[MAROON if len(groups[k]) >= 15 else "#FFFFFF" for k in keys], opacity=.85, line=dict(width=1, color="#000000")),
    ))
    fig.update_geos(projection_type="natural earth", showframe=False, showcoastlines=False, showcountries=True,
                    countrycolor="#2E2E2E", showland=True, landcolor="#1C1C1C", showocean=True, oceancolor=BLUSH,
                    showlakes=False, bgcolor=BLUSH, lataxis_range=[-50, 78], **REGIONS[region])
    fig.update_layout(height=560, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor=BLUSH, dragmode=False,
                      hoverlabel=dict(bgcolor="#111111", bordercolor="#FFFFFF", font=dict(family="Pretendard, Malgun Gothic, sans-serif", size=13, color=INK)))
    event = st.plotly_chart(fig, width="stretch", on_select="rerun", selection_mode="points", key="atlas_map",
                            config={"displayModeBar": False, "scrollZoom": False})
    st.markdown("<div class='ba-small'>점 크기 = 본사를 둔 브랜드 수 · 점을 가리키면 상위 5개, 누르면 아래에 목록이 열립니다.</div>", unsafe_allow_html=True)

    picked = None
    try:
        pts = event.selection.points if event and event.selection else []
        if pts:
            cd = pts[0].get("customdata")
            picked = keys[cd[0] if isinstance(cd, list) else cd if cd is not None else pts[0]["point_index"]]
    except Exception:
        picked = None
    if picked is None and keys:
        picked = next((k for k in keys if k[1] == "Paris"), keys[0])

    if picked:
        brands = groups[picked]
        rows = []
        for i, b in enumerate(brands[:25], 1):
            chips = "".join(f"<span class='ba-chip'>{E(t)}</span>" for t in b["tags"].split("|") if t)
            pop = f"현지 조회 {b['local_views']:,}회 · {b['country']} {b['pop_rank']}위" if b["pop_rank"] else "조회수 자료 없음"
            feat = (E(b["feature"][:330]) + ("…" if len(b["feature"]) > 330 else "")) if b["feature"] \
                else "수집된 문서에 이 브랜드의 제품 특징 문장이 없습니다."
            rows.append(f"<div class='ba-row'><div class='top'><span class='no'>{i:02d}</span><span class='name'>{E(b['display'])}</span>"
                        f"<span class='meta'>{E(short_pos(b))} · {E(b['country'])}<br>{E(pop)}</span></div>"
                        f"<div class='reveal'><p>{feat}<br>{chips} <a href='{E(b['source'])}' target='_blank' "
                        f"style='font-size:11px;letter-spacing:.15em'>WIKIPEDIA ↗</a></p></div></div>")
        st.markdown(f"<div class='ba-night'><div class='ba-kicker'>Selected city · 이름을 가리키면 제품 특징이 펼쳐집니다</div>"
                    f"<div class='ba-city'>{E(picked[0])}</div><div class='ba-small'>{E(picked[1])} · 본사를 둔 브랜드 "
                    f"{len(brands)}개{' · 상위 25개 표시' if len(brands) > 25 else ''}</div>"
                    f"<div class='ba-list'>{''.join(rows)}</div></div>", unsafe_allow_html=True)

    st.markdown("<hr class='ba-rule'><div class='ba-kicker'>Countries · 나라별 조회수 상위 (본사 도시가 없는 브랜드 포함)</div>",
                unsafe_allow_html=True)
    by_country = defaultdict(list)
    for b in INDEX:
        if keep(b, tag, mass_only):
            by_country[b["country"]].append(b)
    cols = st.columns(4)
    for i, country in enumerate(["프랑스", "이탈리아", "영국", "스페인", "독일", "미국", "일본", "대한민국"]):
        top = sorted((b for b in by_country[country] if not b.get("is_company")), key=lambda b: -popularity_score(b))[:6]
        items = "".join(f"<div style=\"font-family:{FONT};font-weight:600;font-size:17px;line-height:1.75;border-bottom:{LINE}\">{E(b['display'])}</div>" for b in top)
        cols[i % 4].markdown(f"<div style='margin:18px 0 8px'><div class='ba-kicker'>{E(country)} · {len(by_country[country])}</div>{items}</div>",
                             unsafe_allow_html=True)

# ====================================================================== 02 BRANDS
INTENT_KO = {"brand": "브랜드 설명", "recommend": "상품 추천", "compare": "비교"}

with tab_brand:
    st.markdown("<div class='ba-kicker'>Brand Explorer · RAG</div>"
                "<div class='ba-big'>무엇을 <em>잘 만드는</em> 브랜드인지, <em>어느 나라</em> 브랜드인지</div>",
                unsafe_allow_html=True)
    examples = ["루이까또즈는 뭘 잘 만들어?", "스페인 가방 브랜드 알려줘", "일본 여행 가면 사 올 만한 운동화 브랜드",
                "HERZ는 어떤 브랜드야?", "이탈리아 국민 신발 브랜드는?"]
    for c, ex in zip(st.columns(len(examples)), examples):
        if c.button(ex, key=f"bx_{ex}", width="stretch"):
            st.session_state.brand_input = ex
    with st.form("brand_form"):
        q = st.text_input("질문", key="brand_input", placeholder="예) 롱샴은 어떤 가방이 유명해?", label_visibility="collapsed")
        f1, f2, _ = st.columns([1, 1, 3])
        k = f1.slider("검색 문서 수 (top-k)", 3, 10, 5)
        use_filter = f2.toggle("메타데이터 필터", value=True)
        asked = st.form_submit_button("ASK THE ATLAS")
    if asked and q.strip():
        with st.spinner("문서를 찾고 답변을 만드는 중…"):
            try:
                out = atlas.ask(q, history=st.session_state.get("brand_hist", []), k=k, use_filter=use_filter)
                st.session_state.brand_out = out
                if out.get("answer"):
                    st.session_state.brand_hist = (st.session_state.get("brand_hist", []) +
                                                   [{"role": "user", "content": q}, {"role": "assistant", "content": out["answer"]}])[-6:]
            except Exception as e:
                st.error(f"답변 생성 중 오류: {e}")
    out = st.session_state.get("brand_out")
    if out:
        info = out["info"]
        chips = [f"의도 · {INTENT_KO[out['intent']]}"]
        chips += [f"브랜드 · {', '.join(info['brand_names'])}"] if info["brand_names"] else []
        chips += [f"국가 · {', '.join(info['countries'])}"] if info["countries"] else []
        chips += [f"품목 · {', '.join(t[3:] for t in info['tags'])}"] if info["tags"] else []
        st.markdown("".join(f"<span class='ba-chip'>{E(c)}</span>" for c in chips), unsafe_allow_html=True)
        if out["intent"] == "recommend" and out.get("table"):
            st.caption("상품 추천 질문으로 분류됨 — 03 · Product AI 탭에서 점수 카드로 볼 수 있습니다.")
            with st.expander("계산된 추천 결과"):
                st.text(out["table"])
        show_answer(out)
        evidence(out["docs"], out.get("citations"))

# ====================================================================== 03 PRODUCT AI
MATERIALS = {"상관없음": None, "천연가죽": "genuine_leather", "가죽(인조 포함)": "any_leather", "나일론·캔버스": "synthetic_textile"}
BAGTYPES = ["상관없음", "크로스백", "백팩", "토트백", "숄더백", "메신저백", "파우치"]
USES = {"상관없음": None, "자전거": "cycling", "통근·통학": "commute", "여행": "travel"}


def known(v, suffix=""):
    return "미확인" if not v or str(v).startswith("unknown") else f"{v}{suffix}"


def product_card(r, tag, sub=""):
    p = r["product"]
    o = min(p["offers"], key=lambda o: o["total_krw"]) if p["offers"] else None
    price = (f"{int(float(o['price'])):,} {o['currency']} ≈ {o['total_krw']:,}원 · {E(o['market_country'])} 공식몰 · {o['observed_at']} 기준 · 배송비·관세 별도"
             if o else "가격 미확인")
    stock = p.get("stock") or ""
    stock_tag = f"<span class='ba-chip ba-unk'>수집 당시 {E(stock)} · 재고는 공식몰에서 확인</span>" if "품절" in stock else ""
    bars = ""
    for v in r["parts"].values():
        lab = f"<span>{v['label']} <small>{int(v['weight'] * 100)}</small></span>"
        bars += (f"<div class='ba-bar'>{lab}<div class='track'></div><span class='u'>미확인</span></div>" if v["score"] is None else
                 f"<div class='ba-bar'>{lab}<div class='track'><div class='fill' style='width:{v['score'] * 20}%'></div></div>"
                 f"<span>{v['score']}/5</span></div>")
    whys = " · ".join(E(v["why"]) for v in r["parts"].values() if v["score"] is not None)
    unk = "".join(f"<span class='ba-chip ba-unk'>{E(u)} 미확인</span>" for u in r["unknown"])
    weight = f"{p['weight_g']}g" if p["weight_g"] else "무게 미확인"
    return (f"<div class='ba-card'><div class='head'><span>{E(tag)}</span><span>{E(p['brand'])} · {E(p['bag_type'])}</span></div>"
            f"<div style='display:flex;justify-content:space-between;align-items:flex-end;gap:20px'><div>"
            f"<div class='title'>{E(p['name'])}</div><div class='ba-small'>{price}</div>"
            f"<div class='ba-small'>소재 {E(known(p['material']))} · 크기 {E(known(p['dimensions_cm'], ' cm'))} · {weight}</div>"
            f"{'<div class=ba-small>' + E(sub) + '</div>' if sub else ''}</div>"
            f"<div style='text-align:right'><div class='score'>{r['score']}</div><div class='ba-small'>적합도 · 공식몰 정보 확인 {r['coverage']}%</div></div></div>"
            f"<div style='margin-top:14px'>{bars}</div><div class='ba-small' style='margin-top:8px'>{whys}</div>{unk}"
            f"{stock_tag}<div class='ba-small' style='margin-top:8px'><a href='{E(SOURCE_URL.get(p['source_id'], ''))}' target='_blank'>공식몰 원문 ↗</a>"
            f" · 제조사 표기 기반 (독립 시험 아님)</div></div>")


PRODUCT_COUNTRIES = sorted({p["origin_country"] for p in PRODUCTS if p.get("origin_country")}, key=lambda c: "프랑스 이탈리아 영국 스페인 독일 미국 일본 대한민국".find(c))
PRODUCT_COUNTRIES = [c.replace("대한민국", "한국") for c in PRODUCT_COUNTRIES]

with tab_prod:
    st.markdown("<div class='ba-kicker'>Product AI · 가방</div>"
                "<div class='ba-big'>나에게 맞는 <em>가방</em>은? <em>왜</em> 그 제품인가?</div>"
                f"<div class='ba-small'>제품 정보는 {' · '.join(PRODUCT_COUNTRIES)} 가방 {len(PRODUCTS)}개만 등록돼 있어요. 신발·의류와 다른 나라 브랜드는 02 탭에서 설명으로 안내합니다.</div>",
                unsafe_allow_html=True)
    default_q = "나는 20대이고 10만 원대 가죽 가방을 찾고 있어. 자전거를 타고 다녀서 내구성이 좋은 제품이면 좋겠어."
    with st.form("prod_form"):
        pq = st.text_area("질문", value=st.session_state.get("prod_q", default_q), height=80, label_visibility="collapsed")
        run = st.form_submit_button("조건 읽고 추천하기")
    if run:
        st.session_state.prod_q = pq
        st.session_state.prod_cond = rank.parse_conditions(pq)
        st.session_state.prod_llm = None
        for w in ("w_budget", "w_mat", "w_type", "w_use"):
            st.session_state.pop(w, None)
    cond = st.session_state.get("prod_cond")
    if cond:
        left, right = st.columns([1, 2.3], gap="large")
        with left:
            st.markdown("<div class='ba-kicker'>질문에서 읽은 조건 · 고칠 수 있어요</div>", unsafe_allow_html=True)
            lo = (cond["budget_min"] or 0) // 10000
            hi = min((cond["budget_max"] + 1) // 10000, 200) if cond["budget_max"] else 200
            budget = st.slider("예산 (만 원, 배송비·관세 제외)", 0, 200, (lo, hi), step=5, key="w_budget")
            mat = st.selectbox("소재", list(MATERIALS), index=list(MATERIALS.values()).index(cond["material"]), key="w_mat")
            bt = st.selectbox("종류", BAGTYPES, index=BAGTYPES.index(cond["bag_type"]) if cond["bag_type"] in BAGTYPES else 0, key="w_type")
            use = st.selectbox("용도", list(USES), index=list(USES.values()).index(cond["use_case"]), key="w_use")
            st.markdown("<div class='ba-small' style='margin-top:10px'>점수 = 내구성 35 · 적합성 30 · 가격 15 · 소재 10 · 보증 10</div>", unsafe_allow_html=True)
        cond = {**cond, "budget_min": budget[0] * 10000 or None,
                "budget_max": (budget[1] * 10000 - 1) if budget[1] < 200 else None,
                "material": MATERIALS[mat], "bag_type": None if bt == "상관없음" else bt, "use_case": USES[use]}
        res = rank.recommend(st.session_state.prod_q, PRODUCTS, cond)
        with right:
            st.markdown(f"<div class='ba-kicker'>해석한 조건 · {E(rank.describe_conditions(cond))}</div>", unsafe_allow_html=True)
            if res["ranked"]:
                for i, r in enumerate(res["ranked"][:3]):
                    st.markdown(product_card(r, f"후보 {'ABC'[i]} · {'우선 검토' if i == 0 else '대안'}"), unsafe_allow_html=True)
            else:
                _want = cond.get("include_country") or []
                _missing = [c for c in _want if c not in {p["origin_country"] for p in PRODUCTS}]
                if _missing:
                    st.info(f"{', '.join(_missing)} 브랜드의 제품 정보는 아직 등록돼 있지 않아요. 02 탭에서 그 나라 브랜드 설명을 볼 수 있습니다.")
                st.warning(f"조건에 맞는 제품이 없습니다. 등록된 제품이 {len(PRODUCTS)}개뿐이라 조건이 겹치면 비는 경우가 많아요. 조건을 넓혀 보세요.")
            for r in res["needs_check"][:3]:
                st.markdown(product_card(r, "확인 필요", f"{r['reason']} — 조건 위반이 아니라 공식몰에 정보가 없음"), unsafe_allow_html=True)
            for r in res["alternatives"]:
                st.markdown(product_card(r, f"조건 완화 대안 · {r['relaxed']}"), unsafe_allow_html=True)
            if res["clarify"]:
                st.markdown("<div class='ba-kicker' style='margin-top:10px'>더 좁히려면</div>" +
                            "".join(f"<div class='ba-small'>— {E(x)}</div>" for x in res["clarify"]), unsafe_allow_html=True)
            with st.expander(f"제외된 제품 {len(res['excluded'])}개와 사유"):
                for e in res["excluded"]:
                    st.markdown(f"- **{E(e['product']['brand'])} {E(e['product']['name'])}** — {E(e['reason'])}")

            st.markdown("<hr class='ba-rule'><div class='ba-kicker'>AI 설명 · 계산된 순위는 바꾸지 않고 근거로 설명만</div>",
                        unsafe_allow_html=True)
            if st.button("근거 문서로 설명 듣기", disabled=not LLM_READY):
                with st.spinner("제품별 근거를 찾아 설명을 쓰는 중…"):
                    try:
                        o = atlas.recommend(st.session_state.prod_q, cond, None)
                        o["citations"] = verify_citations(o["answer"] or "", o["docs"])
                        st.session_state.prod_llm = o
                    except Exception as e:
                        st.error(f"설명 생성 중 오류: {e}")
            if not LLM_READY:
                st.caption("API 키가 설정되면 이 버튼이 켜집니다. 지금은 규칙으로 계산한 점수·근거 카드만 보여 줍니다.")
            o = st.session_state.get("prod_llm")
            if o:
                show_answer(o)
                evidence(o["docs"], o.get("citations"))

# ====================================================================== 04 COMPARE
with tab_cmp:
    st.markdown("<div class='ba-kicker'>Compare</div><div class='ba-big'>나란히 놓고, <em>같은 항목</em>끼리</div>", unsafe_allow_html=True)
    names = {f"{p['brand']} · {p['name']}": p for p in PRODUCTS}
    default = [n for n in names if any(x in n for x in ("러프 포셰트", "토크 링클", "레끌라"))]
    pick = st.multiselect("제품 2~3개", list(names), default=default[:3], max_selections=3)
    if len(pick) >= 2:
        neutral = st.session_state.get("prod_cond") or rank.parse_conditions("")
        fields = [("브랜드 국가", lambda p: BRAND_META.get(p["brand_id"], {}).get("origin_country", "")),
                  ("가격(원화 환산)", lambda p: f"{min(o['total_krw'] for o in p['offers']):,}원" if p["offers"] else "미확인"),
                  ("판매 시장", lambda p: ", ".join(o["market_country"] for o in p["offers"]) or "미확인"),
                  ("소재", lambda p: p["material"]), ("크기(cm)", lambda p: p["dimensions_cm"]),
                  ("무게", lambda p: f"{p['weight_g']}g" if p["weight_g"] else "미확인"),
                  ("착용", lambda p: p["strap"]), ("여밈", lambda p: p["closure"]), ("방수", lambda p: p["water_resistance"]),
                  ("구조·봉제", lambda p: " / ".join(p["construction"]) or "미확인"), ("보증·수선", lambda p: p["warranty"])]
        sc = {n: rank.score_product(names[n], neutral) for n in pick}

        def cell(v):
            v = str(v)
            unk = v == "" or v.startswith(("unknown", "미확인"))
            text = "미확인" + v[7:] if v.startswith("unknown") else (v or "미확인")
            return f"<td{' style=color:' + MAROON + ';font-style:italic' if unk else ''}>{E(text)}</td>"
        head = "".join(f"<th>{E(n.split(' · ', 1)[1])}<br><span class='ba-kicker'>{E(n.split(' · ')[0])}</span></th>" for n in pick)
        body = "".join(f"<tr><td class='ba-kicker'>{lab}</td>{''.join(cell(fn(names[n])) for n in pick)}</tr>" for lab, fn in fields)
        for key, lab in rank.LABELS.items():
            body += f"<tr><td class='ba-kicker'>{lab}</td>" + "".join(
                cell(f"{sc[n]['parts'][key]['score']}/5" if sc[n]["parts"][key]["score"] is not None else "미확인") for n in pick) + "</tr>"
        body += "<tr><td class='ba-kicker'>적합도</td>" + "".join(
            f"<td style='font-family:{FONT};font-weight:800;font-size:38px;color:{MAROON}'>{sc[n]['score']}"
            f"<span class='ba-small'> · 근거 {sc[n]['coverage']}%</span></td>" for n in pick) + "</tr>"
        st.markdown(f"<div class='ba-card' style='overflow-x:auto'><table class='ba-table' style='width:100%;border-collapse:collapse'>"
                    f"<tr><th></th>{head}</tr>{body}</table></div>", unsafe_allow_html=True)
        st.caption("점수는 03 · Product AI 에 마지막으로 넣은 조건 기준(없으면 조건 없음). 모든 값은 제조사 공식몰 표기이며 독립 시험 결과가 아닙니다.")

    st.markdown("<hr class='ba-rule'><div class='ba-kicker'>브랜드 비교 질문 · 비교 대상마다 따로 검색</div>", unsafe_allow_html=True)
    with st.form("cmp_form"):
        cq = st.text_input("비교 질문", value="롱샴이랑 루이까또즈 가방 차이가 뭐야?", label_visibility="collapsed")
        cgo = st.form_submit_button("COMPARE")
    if cgo:
        with st.spinner("브랜드별로 근거를 찾는 중…"):
            try:
                st.session_state.cmp_out = atlas.ask(cq, force_intent="compare")
            except Exception as e:
                st.error(f"오류: {e}")
    co = st.session_state.get("cmp_out")
    if co:
        if co.get("groups"):
            st.caption("대상별 검색 결과: " + " · ".join(f"{g} {n}건" for g, n in co["groups"]))
        show_answer(co)
        evidence(co["docs"], co.get("citations"))

# ====================================================================== 05 SOURCES
with tab_src:
    st.markdown("<div class='ba-kicker'>Sources</div><div class='ba-big'>어디서 왔고, <em>언제</em> 모았고, "
                "무엇을 <em>아직 모르는지</em></div>", unsafe_allow_html=True)
    n_unknown = sum(1 for p in PRODUCTS for f in ("material_class", "strap_class", "closure_class", "water_class", "warranty_class")
                    if p[f] == "unknown")
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("브랜드 (위키백과)", f"{len(INDEX):,}")
    s2.metric("벡터 DB 문서 조각", f"{atlas.ret.col.count():,}")
    s3.metric("제품 (공식몰)", f"{len(PRODUCTS)}")
    s4.metric("제품 스펙 미확인 칸", f"{n_unknown}")
    st.markdown(f"""<div class='ba-card'><div class='head'><span>근거 유형</span><span>사용 원칙</span></div>
<div style='font-size:13.5px;line-height:1.85;margin-top:12px'>
<b>위키백과 (CC BY-SA 4.0)</b> — 브랜드 국가·대표 제품·특징 서술. 영어·한국어 문서를 섹션 단위로 파싱, 500자·overlap 100자 청킹, multilingual-e5-small 임베딩.<br>
<b>위키데이터 (CC0)</b> — 원산지 국가·창립연도·본사 도시·좌표·언어판 수.<br>
<b>위키미디어 조회수</b> — 현지 언어 위키백과 최근 60일 조회수. ‘찾아본 정도’일 뿐 판매량·인지도가 아니며 상품 점수에 쓰지 않음.<br>
<b>제조사 공식몰 (2026-12-21 수집)</b> — 소재·크기·무게·스트랩·여밈·보증. 모두 <i>제조사 주장</i>. 페이지에 없는 값은 unknown 으로 두고 AI가 채우지 않음.<br>
<b>환율</b> — 엔화는 EUR/KRW(하나은행 고시, 12-17) ÷ EUR/JPY(일본은행, 12-14) 교차 추정치. 원화 환산가는 배송비·관세 미포함.<br>
<b>Amazon 상품 데이터</b> — 독립 추천·임베딩 이용 허가 전이므로 연동 모듈(providers/amazon.py)은 비활성.
</div></div>""", unsafe_allow_html=True)
    st.dataframe(load_sources(), width="stretch", hide_index=True)

# ====================================================================== 꼬리말
st.markdown(f"<div class='ba-foot'>{labels('Brand Atlas', '근거 기반', '광고 배제', '2026')}"
            f"<div class='ba-wordmark' style='margin-top:18px'>BRAND <em>ATLAS</em></div>"
            f"<div class='ba-small'>위키백과·위키데이터(CC BY-SA / CC0), 각 브랜드 공식몰 공개 정보 · 딥러닝 기말 개인 프로젝트. "
            f"구매 전 공식 판매처에서 가격·재고·사양을 다시 확인하세요.<br>잘못된 정보는 저장소 Issues 로 알려 주세요. 입력한 질문은 저장하지 않습니다.</div></div>", unsafe_allow_html=True)
