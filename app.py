"""테마트래커 v4 — 카드자동종목표시·종목차트·고정카드크기·공란제거·Noto Sans KR"""

import streamlit as st
import google.generativeai as genai
import pandas as pd
import plotly.graph_objects as go
import json, re, time
from datetime import datetime
from kiwoom_client import KiwoomClient, format_rate, flu_sig_emoji, parse_price

st.set_page_config(page_title="테마트래커", page_icon="📈", layout="wide",
                   initial_sidebar_state="expanded")

# ═══════════════════════════════════════════════════════════
# 세션 초기화
# ═══════════════════════════════════════════════════════════
_def = {
    "kiwoom_client":None, "theme_list":[], "selected_theme":None,
    "theme_detail":None,  "ai_analysis":"", "ai_summaries":{},
    "theme_stocks":{},    "last_refresh":None,
    "view_mode":"card",   "light_mode":False, "rank_data":{},
    "gemini_model_id":"gemini-3.1-flash-lite-preview",
    "selected_stock":None,
    "rank_mkt":"000",
    "rank_stex":"3",
    "rank_selected":None,
    "rank_ai":"",
    "rank_summaries":{},
    "rank_last_tab":"up",
    "fi_stock_info":{},
    "stock_list":[],
    "search_selected":None,
    "search_ai":"",
}
for k,v in _def.items():
    if k not in st.session_state: st.session_state[k] = v

LM = st.session_state.light_mode

# ═══════════════════════════════════════════════════════════
# 색상 팔레트
# ═══════════════════════════════════════════════════════════
if LM:
    C = {
        "app_bg":"#f0f2f8",        "sidebar_bg":"#e4e8f2",
        "card_bg":"#ffffff",        "card_bdr":"#d0d4e4",
        "card_shad":"0 2px 12px rgba(0,0,0,0.09)",
        "txt_pri":"#1a1f36",        "txt_sec":"#5a607a",   "txt_muted":"#8890a8",
        "panel_bg":"#ffffff",       "panel_bdr":"#d0d4e4",
        "divider":"rgba(0,0,0,0.07)",
        "ai_bg":"rgba(0,196,113,0.06)", "ai_bdr":"rgba(0,196,113,0.28)",
        "chart_bg":"#ffffff",
    }
    light_css = """
    /* 앱 배경 */
    .stApp { background:#f4f6fb !important; }
    section[data-testid="stSidebar"] { background:#e8ecf5 !important; }
    .main .block-container { background:#f4f6fb !important; }
    header[data-testid="stHeader"] {
        background:#f4f6fb !important;
        border-bottom:1px solid #d0d4e4 !important;
    }
    header[data-testid="stHeader"] * { color:#1a1f36 !important; }

    /* 전체 텍스트 */
    .stApp * { color:#1a1f36 !important; }

    /* ── 버튼 검정박스 완전 제거 ── */
    /* Streamlit이 렌더하는 모든 버튼 요소 타겟 */
    .stButton button,
    [data-testid^="baseButton"] {
        background-color:#f0f2f8 !important;
        color:#1a1f36 !important;
        border:1px solid #c8cce0 !important;
        box-shadow:none !important;
    }
    .stButton button p,
    [data-testid^="baseButton"] p,
    .stButton button span,
    [data-testid^="baseButton"] span {
        color:#1a1f36 !important;
    }
    .stButton button:hover,
    [data-testid^="baseButton"]:hover {
        background-color:#dde1f0 !important;
        border-color:#aab0cc !important;
    }

    /* primary 버튼 — 초록 */
    [data-testid="baseButton-primary"],
    .stButton button[kind="primary"] {
        background-color:#00C471 !important;
        border-color:#00a85e !important;
    }
    [data-testid="baseButton-primary"] *,
    .stButton button[kind="primary"] p,
    .stButton button[kind="primary"] span {
        color:#ffffff !important;
    }
    [data-testid="baseButton-primary"]:hover {
        background-color:#009F5B !important;
    }

    /* 카드 */
    .tcard { background:#ffffff !important; border-color:#d0d4e4 !important; }
    .tcard * { color:#1a1f36 !important; }

    /* 상승=빨강 / 하락=파랑 (예외 유지) */
    .rate-up, .mini-up { color:#d32f2f !important; }
    .rate-dn, .mini-dn { color:#1565c0 !important; }

    /* 뱃지 */
    .badge-red    { background:rgba(0,196,113,0.15) !important; color:#007a40 !important; }
    .badge-orange { background:rgba(249,115,22,0.12) !important; color:#b85c00 !important; }
    .badge-green  { background:rgba(34,197,94,0.12) !important; color:#1a7a44 !important; }
    .badge-blue   { background:rgba(59,130,246,0.12) !important; color:#1a4d96 !important; }

    /* AI 박스 */
    .ai-box {
        background:rgba(0,196,113,0.06) !important;
        border-color:rgba(0,196,113,0.3) !important;
    }
    .ai-box * { color:#1a1f36 !important; }

    /* 입력 */
    input, textarea, [data-baseweb="input"] input {
        background:#ffffff !important;
        color:#1a1f36 !important;
        border-color:#c0c6d8 !important;
    }

    /* selectbox */
    [data-baseweb="select"] > div {
        background:#ffffff !important;
        color:#1a1f36 !important;
    }
    [data-baseweb="popover"] * {
        background:#ffffff !important;
        color:#1a1f36 !important;
    }

    /* 탭 */
    [data-baseweb="tab-list"] { background:transparent !important; }
    [data-baseweb="tab"] p,
    [data-baseweb="tab"] span { color:#5a607a !important; }
    [aria-selected="true"][data-baseweb="tab"] p,
    [aria-selected="true"][data-baseweb="tab"] span { color:#1a1f36 !important; }

    /* 메트릭 */
    [data-testid="stMetricValue"] * { color:#1a1f36 !important; }
    [data-testid="stMetricLabel"] * { color:#5a607a !important; }

    /* 체크박스·슬라이더 */
    [data-testid="stCheckbox"] * { color:#1a1f36 !important; }

    /* 구분선 */
    hr { border-color:rgba(0,0,0,0.1) !important; }

    /* 스톡 패널 */
    .stock-panel { background:#ffffff !important; border-color:#d0d4e4 !important; }
    """
else:
    C = {
        "app_bg":"#0e1117",         "sidebar_bg":"#1a1d27",
        "card_bg":"rgba(255,255,255,0.045)", "card_bdr":"rgba(255,255,255,0.1)",
        "card_shad":"0 4px 20px rgba(0,0,0,0.4)",
        "txt_pri":"#f1f5f9",        "txt_sec":"#94a3b8",   "txt_muted":"#64748b",
        "panel_bg":"rgba(255,255,255,0.03)", "panel_bdr":"rgba(255,255,255,0.09)",
        "divider":"rgba(255,255,255,0.07)",
        "ai_bg":"rgba(0,196,113,0.07)", "ai_bdr":"rgba(0,196,113,0.3)",
        "chart_bg":"rgba(255,255,255,0.03)",
    }
    light_css = ""

# ═══════════════════════════════════════════════════════════
# CSS — Noto Sans KR (KoPub 돋움체와 가장 유사한 무료 CDN 폰트)
# ═══════════════════════════════════════════════════════════
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700;900&display=swap');
html,body,.stApp,.stApp * {{
    font-family:'Noto Sans KR',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif !important;
    letter-spacing:-0.02em;
}}
{light_css}

/* ── 카드 (고정 높이로 통일) ── */
.tcard {{
    background:{C['card_bg']}; border:1px solid {C['card_bdr']};
    border-radius:16px; padding:14px 14px 10px;
    box-shadow:{C['card_shad']};
    display:flex; flex-direction:column;
    height:330px;          /* ★ 고정 높이 */
    transition:transform 0.15s,box-shadow 0.15s;
    overflow:hidden;
}}
.tcard:hover {{ transform:translateY(-2px); box-shadow:0 8px 28px rgba(0,0,0,0.25); }}
.tcard-compact {{
    border-radius:12px; padding:10px 12px 8px;
    height:220px;          /* ★ 촘촘 고정 높이 */
}}

/* 카드 내부 */
.tcard-bar    {{ height:3px; border-radius:2px; margin-bottom:6px; flex-shrink:0; }}
.tcard-header {{ display:flex; justify-content:space-between; align-items:center; flex-shrink:0; }}
.tcard-rank   {{ font-size:10px; color:{C['txt_muted']}; font-weight:700; letter-spacing:0.06em; }}
.tcard-badge  {{ display:inline-block; padding:2px 8px; border-radius:20px; font-size:10px; font-weight:700; }}
.badge-red    {{ background:rgba(0,196,113,0.15);  color:#00C471; }}
.badge-orange {{ background:rgba(249,115,22,0.15); color:#f97316; }}
.badge-green  {{ background:rgba(34,197,94,0.15);  color:#16a34a; }}
.badge-blue   {{ background:rgba(59,130,246,0.15); color:#3b82f6; }}

.tcard-name         {{ font-size:14px; font-weight:700; color:{C['txt_pri']}; line-height:1.3;
                       margin:3px 0 2px; flex-shrink:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.tcard-name-compact {{ font-size:12px; }}

.tcard-summary      {{ font-size:11px; color:{C['txt_sec']}; line-height:1.6;
                       height:58px; overflow:hidden; flex-shrink:0; }}

/* 미니 종목표 — 고정 영역 */
.mini-stk     {{ font-size:11px; flex:1; overflow:hidden; }}
.mini-row     {{ display:flex; justify-content:space-between; align-items:center;
                  padding:3px 0; border-bottom:1px solid {C['divider']}; }}
.mini-row:last-child {{ border-bottom:none; }}
.mini-nm  {{ font-weight:600; color:{C['txt_pri']}; flex:1;
              white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:80px; }}
.mini-prc {{ color:{C['txt_sec']}; margin:0 4px; font-size:10.5px; white-space:nowrap; }}
.mini-up  {{ color:#ef4444; font-weight:700; min-width:54px; text-align:right; font-size:11px; }}
.mini-dn  {{ color:#3b82f6; font-weight:700; min-width:54px; text-align:right; font-size:11px; }}
.mini-eq  {{ color:{C['txt_muted']}; font-weight:700; min-width:54px; text-align:right; font-size:11px; }}

.tcard-bottom {{ display:flex; justify-content:space-between; align-items:flex-end;
                  margin-top:4px; flex-shrink:0; }}
.tcard-info   {{ font-size:10px; color:{C['txt_muted']}; }}
.tcard-rate   {{ font-size:20px; font-weight:900; }}
.tcard-rate-compact {{ font-size:16px; }}
.rate-up {{ color:#ef4444; }}
.rate-dn {{ color:#3b82f6; }}
.rate-eq {{ color:{C['txt_muted']}; }}

/* ── AI 박스 ── */
.ai-box {{
    background:{C['ai_bg']}; border:1px solid {C['ai_bdr']};
    border-radius:12px; padding:14px 16px;
    font-size:13.5px; line-height:1.82; color:{C['txt_pri']};
}}

/* ── 구분선 ── */
.sdiv {{ border:none; border-top:1px solid {C['divider']}; margin:3px 0; }}

/* ── 섹션 헤더 ── */
.sec-title {{ font-size:15px; font-weight:700; color:{C['txt_pri']}; }}

/* ── 종목 차트 패널 ── */
.stock-panel {{
    background:{C['chart_bg']}; border:1px solid {C['panel_bdr']};
    border-radius:14px; padding:16px; margin-top:10px;
}}
.stock-panel-hdr {{
    display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;
}}
.stock-title {{ font-size:16px; font-weight:700; color:{C['txt_pri']}; }}


</style>""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# 헬퍼
# ═══════════════════════════════════════════════════════════
def sf(v):
    try: return float(str(v).replace(",",""))
    except: return 0.0

def rate_info(r):
    v = sf(r)
    if v > 0:  return "#ef4444","▲","rate-up"
    if v < 0:  return "#3b82f6","▼","rate-dn"
    return C['txt_muted'],"─","rate-eq"

def mini_cls(r): v=sf(r); return "mini-up" if v>0 else "mini-dn" if v<0 else "mini-eq"

def momentum_badge(r):
    v=sf(r)
    if v>=5:  return "강세","badge-red"
    if v>=2:  return "상승","badge-orange"
    if v>=0:  return "약상승","badge-green"
    return "하락","badge-blue"

def bar_grad(r):
    v=sf(r)
    if v>=5:  return "linear-gradient(90deg,#ef4444,#f97316)"
    if v>=2:  return "linear-gradient(90deg,#f97316,#fbbf24)"
    if v>=0:  return "linear-gradient(90deg,#84cc16,#22c55e)"
    return "linear-gradient(90deg,#3b82f6,#6366f1)"

def fmt_prc(v):
    try: return f"{abs(int(float(str(v).replace(',',''))))  :,}원"
    except: return f"{v}원"

def fmt_qty(v):
    try: return f"{int(float(str(v).replace(',',''))):,}"
    except: return str(v)

# ═══════════════════════════════════════════════════════════
# 사이드바
# ═══════════════════════════════════════════════════════════
with st.sidebar:
    _lm_new = st.checkbox("☀️ 라이트 모드", value=st.session_state.light_mode, key="lm_cb")
    if _lm_new != st.session_state.light_mode:
        st.session_state.light_mode = _lm_new
        st.rerun()

    st.markdown("---\n### 🔑 키움 API")
    # Streamlit Cloud secrets 자동 로드 (없으면 직접 입력)
    try:
        _ak = st.secrets.get("KIWOOM_APPKEY","")
        _sk = st.secrets.get("KIWOOM_SECRETKEY","")
        _gk = st.secrets.get("GEMINI_API_KEY","")
    except Exception:
        _ak = _sk = _gk = ""
    appkey    = st.text_input("App Key",    value=_ak, type="password", placeholder="키움 앱키")
    secretkey = st.text_input("Secret Key", value=_sk, type="password", placeholder="시크릿키")
    use_mock  = st.checkbox("모의투자 API", value=False)
    if _ak: st.caption("✅ Secrets에서 자동 로드됨")

    st.markdown("---\n### 🤖 Gemini AI")
    gemini_key = st.text_input("API Key", value=_gk, type="password", placeholder="AIza...")
    if st.button("🔍 모델 ID 조회", use_container_width=True) and gemini_key:
        import google.generativeai as _g; _g.configure(api_key=gemini_key)
        try:
            ids = sorted([m.name.replace("models/","") for m in _g.list_models()
                          if "generateContent" in m.supported_generation_methods and "flash" in m.name.lower()])
            st.code("\n".join(ids))
        except Exception as e: st.error(str(e))
    mid = st.text_input("모델 ID", value=st.session_state.gemini_model_id, key="mid",
                         help="현재 고정 모델: gemini-2.5-flash-preview-05-20")
    st.session_state.gemini_model_id = mid
    st.caption("🔑 [API 키 발급](https://aistudio.google.com/apikey)")

    st.markdown("---\n### 📊 조회 설정")
    sort_opt = st.selectbox("정렬", ["3","1","4","2"], format_func=lambda x:{
        "1":"📈 기간수익률↑","2":"📉 기간수익률↓",
        "3":"🔺 오늘 등락률↑","4":"🔻 오늘 등락률↓"}[x])
    date_tp  = st.selectbox("기간", ["1","5","10","20"], format_func=lambda x:f"{x}일")
    mkt_tp   = st.selectbox("거래소", ["1","2","3"],
                             format_func=lambda x:{"1":"KRX","2":"NXT","3":"통합"}[x])
    st.markdown("---")
    auto_ref = st.checkbox("자동 새로고침", value=False)
    ref_sec  = st.slider("간격(초)",30,300,60,30) if auto_ref else 60
    st.markdown("---")
    conn_btn = st.button("🔌 연결 & 데이터 로드", use_container_width=True, type="primary")
    if st.session_state.last_refresh:
        st.caption(f"업데이트: {st.session_state.last_refresh.strftime('%H:%M:%S')}")

# ═══════════════════════════════════════════════════════════
# 데이터 로드
# ═══════════════════════════════════════════════════════════
def load_theme_data():
    if not appkey or not secretkey: st.error("API 키를 입력해주세요."); return
    with st.spinner("📡 키움 API 연결 중..."):
        try:
            c = KiwoomClient(appkey, secretkey, use_mock=use_mock)
            themes = c.get_theme_list(sort=sort_opt, date_tp=date_tp, stex_tp=mkt_tp)
            st.session_state.update({
                "kiwoom_client":c, "theme_list":themes,
                "last_refresh":datetime.now(), "selected_theme":None,
                "theme_detail":None, "ai_analysis":"",
                "ai_summaries":{}, "theme_stocks":{}, "selected_stock":None,
            })
            st.success(f"✅ 테마 {len(themes)}개 로드 완료!")
        except Exception as e: st.error(f"❌ {e}")

def load_all_stocks_batch():
    """전체 테마 종목 일괄 로드 (카드 자동 표시용)"""
    c = st.session_state.kiwoom_client
    themes = st.session_state.theme_list[:30]
    if not c or not themes: return
    prog = st.progress(0, text="전체 종목 로딩 중...")
    for i, t in enumerate(themes):
        gcd = t.get("thema_grp_cd","")
        if gcd not in st.session_state.theme_stocks:
            try:
                detail = c.get_theme_stocks(gcd, date_tp=date_tp, stex_tp=mkt_tp)
                if isinstance(detail,dict):
                    st.session_state.theme_stocks[gcd] = detail.get("thema_comp_stk",[])
                time.sleep(0.15)   # rate limit 방지
            except Exception:
                pass
        prog.progress((i+1)/len(themes), text=f"종목 로딩 중... ({i+1}/{len(themes)})")
    prog.empty()

def load_theme_detail(theme: dict):
    st.session_state.selected_theme = theme
    st.session_state.ai_analysis    = ""
    st.session_state.theme_detail   = None
    st.session_state.selected_stock = None
    c = st.session_state.kiwoom_client
    if not c: st.error("먼저 연결해주세요."); return
    gcd = theme.get("thema_grp_cd","")
    with st.spinner(f"📊 '{theme.get('thema_nm','')}' 종목 로딩 중..."):
        try:
            detail = c.get_theme_stocks(gcd, date_tp=date_tp, stex_tp=mkt_tp)
            st.session_state.theme_detail = detail
            if isinstance(detail,dict):
                st.session_state.theme_stocks[gcd] = detail.get("thema_comp_stk",[])
        except Exception as e: st.error(f"종목 조회 오류: {e}")

if conn_btn: load_theme_data()
if auto_ref and st.session_state.last_refresh:
    if (datetime.now()-st.session_state.last_refresh).seconds >= ref_sec:
        load_theme_data(); st.rerun()

# ═══════════════════════════════════════════════════════════
# AI 함수
# ═══════════════════════════════════════════════════════════
def bulk_ai(themes):
    if not gemini_key: st.warning("Gemini API Key를 입력해주세요."); return
    today = datetime.now().strftime("%Y년 %m월 %d일")
    lines = "\n".join([
        f'코드={t.get("thema_grp_cd","")}, 테마={t.get("thema_nm","")}, '
        f'등락률={t.get("flu_rt","0")}%, 주요종목={t.get("main_stk","")}'
        for t in themes[:30]])
    prompt = (
        f"오늘은 {today}입니다. 한국 주식 전문 애널리스트로서 "
        "아래 각 테마의 상승 이유·핵심 이슈 3가지를 각각 25자 이내로 작성하세요.\n"
        "반드시 아래 JSON만 출력(설명·마크다운 없이):\n"
        '{"코드": ["이슈A", "이슈B", "이슈C"], ...}\n\n'
        f"테마 목록:\n{lines}"
    )
    with st.spinner("🤖 전체 테마 AI 분석 중..."):
        try:
            genai.configure(api_key=gemini_key)
            resp = genai.GenerativeModel(st.session_state.gemini_model_id).generate_content(prompt)
            m = re.search(r'\{.*\}', resp.text, re.DOTALL)
            if m:
                data = json.loads(m.group())
                def to_blt(v):
                    if isinstance(v,list): return "".join([f"<span style='display:block;margin:0 0 1px'>• {i}</span>" for i in v])
                    parts = [p.strip() for p in re.split(r'\s*[0-9]+\.', str(v)) if p.strip()]
                    return "".join([f"<span style='display:block;margin:0'>• {p}</span>" for p in parts]) if len(parts)>1 else str(v)
                st.session_state.ai_summaries = {str(k): to_blt(v) for k,v in data.items()}
                st.success(f"✅ {len(data)}개 테마 분석 완료!")
            else: st.error("JSON 파싱 실패.")
        except Exception as e:
            if "429" in str(e): st.error("⚠️ 할당량 초과(429). 잠시 후 재시도하세요.")
            else: st.error(f"AI 오류: {e}")

def full_ai(theme, stocks):
    if not gemini_key: st.warning("Gemini API Key를 입력해주세요."); return
    today = datetime.now().strftime("%Y년 %m월 %d일")
    stk_txt = "\n".join([
        f"- {s.get('stk_nm','')}({s.get('stk_cd','')}): "
        f"현재가 {fmt_prc(s.get('cur_prc','0'))}, 등락률 {s.get('flu_rt','')}%, 거래량 {fmt_qty(s.get('acc_trde_qty','0'))}"
        for s in stocks[:5]])
    prompt = f"""오늘은 {today}입니다. 한국 주식시장 전문 애널리스트로서 아래 테마를 상세 분석해주세요.

【테마】{theme.get('thema_nm','')} | 오늘 {theme.get('flu_rt','0')}% | 기간수익 {theme.get('dt_prft_rt','0')}% | 상승 {theme.get('rising_stk_num','0')}개

【주요 구성 종목】
{stk_txt}

다음 항목으로 분석해주세요:
1. **📌 테마 상승 이유/재료** (핵심 2~3가지, 구체적으로)
2. **🔥 상승 모멘텀 강도** (약함/보통/강함/매우강함 + 근거)
3. **📰 관련 이슈** (최신 경제·정책·기술 흐름)
4. **⚠️ 투자 주의사항** (리스크 1~2가지)"""
    try:
        genai.configure(api_key=gemini_key)
        model = genai.GenerativeModel(st.session_state.gemini_model_id)
        ph = st.empty(); full = ""
        for chunk in model.generate_content(prompt, stream=True):
            if chunk.text:
                full += chunk.text
                ph.markdown(f'<div class="ai-box">{full}▌</div>', unsafe_allow_html=True)
        # 스트리밍 완료 후 placeholder 비우고 session_state에 저장 → rerun으로 아래 블록만 표시
        ph.empty()
        st.session_state.ai_analysis = full
        st.rerun()
    except Exception as e:
        if "429" in str(e): st.error("⚠️ 할당량 초과(429).")
        else: st.error(f"AI 오류: {e}")

# ═══════════════════════════════════════════════════════════
# 종목 차트 패널

# ═══════════════════════════════════════════════════════════
# 급등 히스토리 — "이 종목 과거엔 왜 급등했을까?"
# ═══════════════════════════════════════════════════════════
def render_surge_history(stk_cd: str, stk_nm: str, c_client):
    """
    키움 일봉 데이터(ka10081)에서 급등일(5% 이상)을 찾아
    Gemini AI로 급등 이유를 분석합니다.
    (증권플러스 앱의 '이 종목 과거엔 왜 급등했을까?' 기능과 동일한 콘셉트)
    """
    divider = C["divider"]
    txt_pri = C["txt_pri"]; txt_sec = C["txt_sec"]; txt_mut = C["txt_muted"]

    st.markdown(
        f"<div style='font-size:16px;font-weight:800;color:{txt_pri};margin-bottom:8px'>"
        f"🔥 {stk_nm} — 과거엔 왜 급등했을까?</div>",
        unsafe_allow_html=True)
    st.caption("일봉 데이터에서 ±5% 이상 급등일을 추출하고 Gemini AI가 당시 시장 상황·이슈를 분석합니다.")

    thresh_col, ai_col = st.columns([1,2])
    with thresh_col:
        threshold = st.slider("급등 기준 (%)", 3, 15, 5, 1, key=f"surge_thr_{stk_cd}")
    with ai_col:
        run_btn = st.button("🔍 급등 히스토리 분석", use_container_width=True,
                            type="primary", key=f"surge_run_{stk_cd}")

    if not run_btn: return
    if not gemini_key:
        st.warning("Gemini API Key를 사이드바에 입력해주세요."); return

    # 일봉 데이터 로드
    with st.spinner("일봉 데이터 로딩 중..."):
        rows = c_client.get_daily_chart(stk_cd) if c_client else []

    if not rows:
        st.info("일봉 데이터가 없습니다."); return

    try:
        df = pd.DataFrame(rows)
        df["x"] = pd.to_datetime(df["dt"].astype(str), format="%Y%m%d", errors="coerce")
        df = df.dropna(subset=["x"]).sort_values("x")
        df["C"] = df["cur_prc"].apply(parse_price)
        df["flu"] = df["pred_pre"].apply(lambda v: float(str(v).replace(",","")) if v else 0)
        df["flu_rt"] = df.apply(
            lambda row: (row["flu"] / max(row["C"] - row["flu"], 1)) * 100
            if row["C"] > 0 else 0, axis=1
        )
    except Exception as e:
        st.error(f"데이터 파싱 오류: {e}"); return

    # 급등일 추출 (threshold% 이상) — 날짜 내림차순(최신 먼저)
    surge_df = df[df["flu_rt"] >= threshold].sort_values("x", ascending=False).head(15)

    if surge_df.empty:
        st.info(f"{threshold}% 이상 급등한 날이 없습니다. 기준을 낮춰보세요."); return

    st.markdown(
        f"<div style='font-size:13px;color:{txt_sec};margin:6px 0 10px'>"
        f"총 <b style='color:{txt_pri}'>{len(surge_df)}개</b> 급등일 발견 "
        f"(기준: +{threshold}% 이상) — AI 분석 시작합니다...</div>",
        unsafe_allow_html=True)

    # 분석할 날짜 목록 구성
    surge_list = []
    for _, row in surge_df.iterrows():
        surge_list.append({
            "date": row["x"].strftime("%Y-%m-%d"),
            "rate": round(row["flu_rt"], 2),
            "price": int(row["C"]),
        })

    surge_txt = "\n".join([f"- {s['date']}: +{s['rate']}% (종가 {s['price']:,}원)" for s in surge_list])

    today_str = datetime.now().strftime("%Y년 %m월 %d일")
    prompt = f"""오늘은 {today_str}입니다. 한국 주식 전문 애널리스트입니다.

종목명: {stk_nm} (코드: {stk_cd})

아래는 이 종목의 과거 급등일 목록입니다:
{surge_txt}

각 급등일마다 당시 한국 주식시장·경제·정책·기업 이슈를 기반으로 급등 이유를 분석해주세요.
반드시 아래 JSON 형식으로만 출력 (설명·마크다운 없이):
[
  {{"date": "YYYY-MM-DD", "rate": 숫자, "theme": "테마/섹터", "reason": "급등 이유 (50자 이내)"}},
  ...
]"""

    try:
        import google.generativeai as genai
        genai.configure(api_key=gemini_key)
        model = genai.GenerativeModel(st.session_state.gemini_model_id)
        resp = model.generate_content(prompt)
        text = resp.text.strip()

        import json, re
        m = re.search(r'\[.*\]', text, re.DOTALL)
        if not m:
            st.error("AI 응답 파싱 실패. 다시 시도해주세요."); return

        items = json.loads(m.group())
        # 날짜 내림차순 정렬 (최신 먼저)
        items = sorted(items, key=lambda x: x.get("date",""), reverse=True)

        # 결과 테이블
        st.markdown(
            f"<div style='background:{C["ai_bg"]};border:1px solid {C["ai_bdr"]};"
            f"border-radius:12px;padding:14px 16px'>",
            unsafe_allow_html=True)

        # 헤더
        hc = st.columns([1.2,0.8,1.2,4])
        for col, lbl in zip(hc, ["날짜","상승률","테마","상승 이유"]):
            col.markdown(f"<span style='font-size:12px;color:{txt_mut};font-weight:600'>{lbl}</span>",
                         unsafe_allow_html=True)
        st.markdown(f"<hr style='border-color:{divider};margin:3px 0 4px'>", unsafe_allow_html=True)

        for item in items:
            rc = st.columns([1.2,0.8,1.2,4])
            rate_val = float(item.get("rate",0))
            rate_clr = "#ef4444" if rate_val > 0 else "#3b82f6"
            theme_txt = item.get("theme","")
            reason_txt = item.get("reason","")
            date_txt = item.get("date","")

            rc[0].markdown(f"<span style='font-size:13px;color:{txt_pri}'>{date_txt}</span>",
                           unsafe_allow_html=True)
            rc[1].markdown(f"<span style='font-size:13px;font-weight:700;color:{rate_clr}'>+{rate_val:.2f}%</span>",
                           unsafe_allow_html=True)
            rc[2].markdown(
                f"<span style='background:rgba(59,130,246,0.15);color:#60a5fa;"
                f"font-size:11px;font-weight:600;padding:1px 6px;border-radius:8px'>{theme_txt}</span>",
                unsafe_allow_html=True)
            rc[3].markdown(f"<span style='font-size:13px;color:{txt_sec}'>{reason_txt}</span>",
                           unsafe_allow_html=True)
            st.markdown(f"<hr style='border-color:{divider};margin:2px 0'>", unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

    except Exception as e:
        if "429" in str(e): st.error("⚠️ 할당량 초과(429). 잠시 후 재시도하세요.")
        else: st.error(f"AI 오류: {e}")


# ═══════════════════════════════════════════════════════════
def make_candle_fig(rows: list, x_col: str, title: str) -> go.Figure:
    """OHLCV → 캔들 + MA5/20/60/120/240 + 골든크로스 + 일목균형표 + 거래량"""
    if not rows: return None
    try:
        df = pd.DataFrame(rows)
        if x_col == "cntr_tm":
            df["x"] = pd.to_datetime(df["cntr_tm"].astype(str), format="%Y%m%d%H%M%S", errors="coerce")
        else:
            df["x"] = pd.to_datetime(df["dt"].astype(str), format="%Y%m%d", errors="coerce")
        df = df.dropna(subset=["x"]).sort_values("x")
        df["O"] = df["open_pric"].apply(parse_price)
        df["H"] = df["high_pric"].apply(parse_price)
        df["L"] = df["low_pric"].apply(parse_price)
        df["C"] = df["cur_prc"].apply(parse_price)
        df["V"] = df["trde_qty"].apply(parse_price)
    except Exception:
        return None

    # 분봉이면 MA/일목 생략 (데이터 적음)
    is_minute = (x_col == "cntr_tm")

    bg   = "rgba(0,0,0,0)"
    txt  = C["txt_sec"]
    grid = C["divider"]
    up_c, dn_c = "#ef4444", "#3b82f6"

    # ── 이동평균선 ───────────────────────────────────────────
    df["MA5"]   = df["C"].rolling(5,   min_periods=1).mean()
    df["MA20"]  = df["C"].rolling(20,  min_periods=1).mean()
    if not is_minute:
        df["MA60"]  = df["C"].rolling(60,  min_periods=1).mean()
        df["MA120"] = df["C"].rolling(120, min_periods=1).mean()
        df["MA240"] = df["C"].rolling(240, min_periods=1).mean()

    gc_dates, dc_dates = [], []  # 골든크로스 표시 제거

    # ── 일목균형표 (숏=9, 미드=26, 롱=52) ───────────────────
    def ichi_line(hi, lo, n):
        h = hi.rolling(n, min_periods=1).max()
        l = lo.rolling(n, min_periods=1).min()
        return (h + l) / 2

    if not is_minute:
        ichi_conv = ichi_line(df["H"], df["L"], 9)   # 전환선
        ichi_base = ichi_line(df["H"], df["L"], 26)  # 기준선
        ichi_a    = ((ichi_conv + ichi_base) / 2).shift(26)  # 선행스팬A
        ichi_b    = ichi_line(df["H"], df["L"], 52).shift(26)  # 선행스팬B

    v_colors = [up_c if c>=o else dn_c for c,o in zip(df["C"],df["O"])]
    disp = df.tail(120) if not is_minute else df  # 차트에 표시할 범위

    from plotly.subplots import make_subplots
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        row_heights=[0.74, 0.26],
        vertical_spacing=0.02,
    )

    # 캔들 (표시 범위)
    fig.add_trace(go.Candlestick(
        x=disp["x"], open=disp["O"], high=disp["H"], low=disp["L"], close=disp["C"],
        name="주가",
        increasing=dict(fillcolor=up_c, line=dict(color=up_c, width=0.8)),
        decreasing=dict(fillcolor=dn_c, line=dict(color=dn_c, width=0.8)),
        whiskerwidth=0.3,
    ), row=1, col=1)

    # MA 선
    ma_cfg = [
        ("MA5",   "#fbbf24", 1.1),
        ("MA20",  "#a78bfa", 1.1),
    ]
    if not is_minute:
        ma_cfg += [
            ("MA60",  "#34d399", 1.0),
            ("MA120", "#f87171", 1.0),
            ("MA240", "#60a5fa", 1.0),
        ]
    for col_nm, color, w in ma_cfg:
        d = df.tail(120) if not is_minute else df
        if col_nm in d.columns:
            fig.add_trace(go.Scatter(
                x=d["x"], y=d[col_nm], name=col_nm,
                line=dict(color=color, width=w), mode="lines",
                hoverinfo="skip",
            ), row=1, col=1)

    # 일목균형표 구름 + 선 (disp 범위)
    if not is_minute:
        d = df.tail(120)
        ia = ichi_a.iloc[-120:].values if len(ichi_a)>=120 else ichi_a.values
        ib = ichi_b.iloc[-120:].values if len(ichi_b)>=120 else ichi_b.values
        dx = d["x"].values
        # 선행스팬 A·B
        fig.add_trace(go.Scatter(x=dx, y=ia, name="선행A",
            line=dict(color="rgba(52,211,153,0.5)", width=0.8), mode="lines",
            hoverinfo="skip"), row=1, col=1)
        fig.add_trace(go.Scatter(x=dx, y=ib, name="선행B", fill="tonexty",
            fillcolor="rgba(100,100,180,0.08)",
            line=dict(color="rgba(167,139,250,0.5)", width=0.8), mode="lines",
            hoverinfo="skip"), row=1, col=1)
        # 전환선·기준선
        fig.add_trace(go.Scatter(x=dx, y=ichi_conv.iloc[-120:].values, name="전환선",
            line=dict(color="#fb923c", width=0.9, dash="dot"), mode="lines",
            hoverinfo="skip"), row=1, col=1)
        fig.add_trace(go.Scatter(x=dx, y=ichi_base.iloc[-120:].values, name="기준선",
            line=dict(color="#818cf8", width=0.9, dash="dot"), mode="lines",
            hoverinfo="skip"), row=1, col=1)

    # 골든크로스/데드크로스 표시 제거

    # 거래량 바
    fig.add_trace(go.Bar(
        x=disp["x"], y=disp["V"], name="거래량",
        marker_color=v_colors, marker_line_width=0, opacity=0.6,
    ), row=2, col=1)

    fig.update_layout(
        height=420, margin=dict(l=4,r=4,t=28,b=4),
        xaxis_rangeslider_visible=False,
        paper_bgcolor=bg, plot_bgcolor=bg,
        showlegend=True,
        legend=dict(
            orientation="h", x=0, y=1.06,
            font=dict(size=9, color=txt),
            bgcolor="rgba(0,0,0,0)",
            itemsizing="constant",
        ),
        font=dict(family="Noto Sans KR,sans-serif", size=10, color=txt),
        title=dict(text=title, font=dict(size=12, color=C["txt_pri"]), x=0),
    )
    ax = dict(tickfont=dict(size=8,color=txt), gridcolor=grid,
              linecolor=grid, showgrid=True, zeroline=False)
    fig.update_xaxes(**ax)
    fig.update_yaxes(**ax)
    fig.update_yaxes(tickformat=",", side="right", row=1)
    fig.update_yaxes(showticklabels=False, row=2)
    return fig

def render_stock_panel():
    """선택 종목 차트 + 세부정보 패널"""
    sel = st.session_state.selected_stock
    if not sel: return

    stk_cd = sel["cd"]; stk_nm = sel["nm"]
    s_data = sel.get("stk_data", {})
    flu_rt = s_data.get("flu_rt","0")
    clr,arr,_ = rate_info(flu_rt)

    st.markdown(
        f"<div class='stock-panel'>"
        f"<div class='stock-panel-hdr'>"
        f"<span class='stock-title'>{stk_nm} "
        f"<span style='color:{C['txt_muted']};font-size:12px;font-weight:400'>{stk_cd}</span></span>"
        f"<span style='color:{clr};font-size:18px;font-weight:800'>{arr} {format_rate(flu_rt)}</span>"
        f"</div>",
        unsafe_allow_html=True)

    # 현재가 / 거래량 요약
    i1,i2,i3 = st.columns(3)
    i1.metric("현재가", fmt_prc(s_data.get("cur_prc","0")))
    i2.metric("전일대비", fmt_prc(s_data.get("pred_pre","0")))
    i3.metric("거래량",  fmt_qty(s_data.get("acc_trde_qty","0")))

    # 탭 선택
    c_client = st.session_state.kiwoom_client
    tabs = st.tabs(["📊 분봉(3분)","📅 일봉","📆 월봉","🔥 급등 히스토리"])

    with tabs[0]:
        with st.spinner("분봉 데이터 로딩 중..."):
            rows = c_client.get_minute_chart(stk_cd, tic_scope="3") if c_client else []
        fig = make_candle_fig(rows, "cntr_tm", f"{stk_nm} — 3분봉")
        if fig: st.plotly_chart(fig, use_container_width=True)
        else:   st.info("분봉 데이터가 없습니다.")

    with tabs[1]:
        with st.spinner("일봉 데이터 로딩 중..."):
            rows = c_client.get_daily_chart(stk_cd) if c_client else []
        fig = make_candle_fig(rows, "dt", f"{stk_nm} — 일봉")
        if fig: st.plotly_chart(fig, use_container_width=True)
        else:   st.info("일봉 데이터가 없습니다.")

    with tabs[2]:
        with st.spinner("월봉 데이터 로딩 중..."):
            rows = c_client.get_monthly_chart(stk_cd) if c_client else []
        fig = make_candle_fig(rows, "dt", f"{stk_nm} — 월봉")
        if fig: st.plotly_chart(fig, use_container_width=True)
        else:   st.info("월봉 데이터가 없습니다.")

    with tabs[3]:
        render_surge_history(stk_cd, stk_nm, c_client)

    st.markdown("</div>", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# 카드 HTML
# ═══════════════════════════════════════════════════════════
def card_html(t: dict, idx: int, compact: bool) -> str:
    gcd    = t.get("thema_grp_cd","")
    name   = t.get("thema_nm","")
    flu_rt = t.get("flu_rt","0")
    rising = t.get("rising_stk_num","0")
    total  = t.get("stk_num","0")

    clr,arr,cls = rate_info(flu_rt)
    btxt,bcls   = momentum_badge(flu_rt)
    bg          = bar_grad(flu_rt)
    summary     = st.session_state.ai_summaries.get(str(gcd),"")
    cached      = st.session_state.theme_stocks.get(gcd,[])

    # 요약
    sum_html = ""
    if summary and not compact:
        sum_html = f"<div class='tcard-summary'>{summary}</div>"
    elif not compact:
        sum_html = f"<div class='tcard-summary' style='opacity:0.28;font-size:10px'>AI 분석 대기중...</div>"

    # 미니 종목표 — 항상 상위 3종목 표시 (캐시 있으면 실제 데이터, 없으면 main_stk)
    stk_html = ""
    if cached:
        top3 = sorted(cached, key=lambda s: -sf(s.get("flu_rt",0)))[:3]
        rows = ""
        for s in top3:
            fr  = s.get("flu_rt","0")
            rc  = mini_cls(fr)
            av  = "▲" if sf(fr)>0 else "▼" if sf(fr)<0 else "─"
            rows += (
                f"<div class='mini-row'>"
                f"<span class='mini-nm'>{s.get('stk_nm','-')}</span>"
                f"<span class='mini-prc'>{fmt_prc(s.get('cur_prc','0'))}</span>"
                f"<span class='{rc}'>{av}{format_rate(fr)}</span>"
                f"</div>"
            )
        stk_html = f"<div class='mini-stk'>{rows}</div>"
    else:
        ms = t.get("main_stk","")
        muted = C['txt_muted']
        stk_html = (
            f"<div class='mini-stk' style='padding:3px 0;color:{muted};font-size:11px'>{ms}</div>"
            if ms else ""
        )

    nm_cls   = "tcard-name" + (" tcard-name-compact" if compact else "")
    rate_cls = "tcard-rate" + (" tcard-rate-compact" if compact else "")
    card_cls = "tcard" + (" tcard-compact" if compact else "")

    return f"""
<div class='{card_cls}'>
  <div style='flex:1;overflow:hidden;display:flex;flex-direction:column;gap:3px'>
    <div class='tcard-bar' style='background:{bg}'></div>
    <div class='tcard-header'>
      <span class='tcard-rank'>#{idx}</span>
      <span class='tcard-badge {bcls}'>{btxt}</span>
    </div>
    <div class='{nm_cls}'>{name}</div>
    {sum_html}
    {stk_html}
  </div>
  <div class='tcard-bottom'>
    <span class='tcard-info'>상승 {rising}/{total}</span>
    <span class='{rate_cls} {cls}'>{arr} {format_rate(flu_rt)}</span>
  </div>
</div>"""

# ═══════════════════════════════════════════════════════════
# 상세 패널
# ═══════════════════════════════════════════════════════════
def render_detail_panel():
    theme  = st.session_state.selected_theme
    detail = st.session_state.theme_detail
    stocks = detail.get("thema_comp_stk",[]) if isinstance(detail,dict) else []
    gcd    = theme.get("thema_grp_cd","")

    flu_rt = theme.get("flu_rt","0")
    clr,arr,_ = rate_info(flu_rt)

    st.markdown(
        f"<div style='font-size:17px;font-weight:800;color:{C['txt_pri']};margin-bottom:6px'>"
        f"{flu_sig_emoji(theme.get('flu_sig','3'))} {theme.get('thema_nm','')}&nbsp;"
        f"<span style='color:{clr}'>{arr} {format_rate(flu_rt)}</span></div>",
        unsafe_allow_html=True)

    m1,m2,m3,m4 = st.columns(4)
    m1.metric("오늘 등락률", format_rate(flu_rt))
    m2.metric("기간 수익률", format_rate(theme.get("dt_prft_rt","0")))
    m3.metric("전체 종목수", f"{theme.get('stk_num','0')}개")
    rn=int(theme.get("rising_stk_num","0") or 0)
    fn=int(theme.get("fall_stk_num","0")   or 0)
    m4.markdown(
        f"<div style='font-size:12px;font-weight:600;color:{C['txt_sec']};margin-top:4px'>상승 / 하락</div>"
        f"<div style='font-size:20px;font-weight:900'>"
        f"<span style='color:#ef4444'>{rn}</span>"
        f"<span style='color:{C['txt_muted']}'> / </span>"
        f"<span style='color:#3b82f6'>{fn}</span></div>",
        unsafe_allow_html=True)

    # ── AI 분석 ──────────────────────────────────────────
    st.markdown(
        f"<div style='display:flex;align-items:center;justify-content:space-between;"
        f"margin-bottom:4px'>"
        f"<span style='font-size:13px;font-weight:700;color:{C["txt_pri"]}'>🤖 AI 모멘텀 분석</span>"
        f"</div>",
        unsafe_allow_html=True)

    if st.button("▶ AI 분석 실행", use_container_width=True, type="primary", key="ai_run"):
        full_ai(theme, stocks)

    card_sum = st.session_state.ai_summaries.get(str(gcd),"")
    if card_sum:
        st.markdown(
            f'<div class="ai-box" style="margin:6px 0"><b>📌 핵심 요약</b><br>{card_sum}</div>',
            unsafe_allow_html=True)
    if st.session_state.ai_analysis:
        # 전체 너비 AI 박스 — 스크롤 가능하도록 max-height 설정
        st.markdown(
            f'<div class="ai-box" style="margin-top:6px;max-height:420px;'
            f'overflow-y:auto">{st.session_state.ai_analysis}</div>',
            unsafe_allow_html=True)
    elif not card_sum:
        st.markdown(
            f"<div style='padding:10px 0;color:{C["txt_muted"]};font-size:12px;text-align:center'>"
            f"위 버튼을 눌러 AI 분석을 실행하세요.</div>",
            unsafe_allow_html=True)

    st.markdown(f"<hr style='border-color:{C['divider']};margin:6px 0'>", unsafe_allow_html=True)

    # ── 테마 분석 탭: 구성 종목 / 급등 히스토리 ─────────────
    dtab1, dtab2 = st.tabs(["📋 구성 종목", "🔥 급등 히스토리"])

    with dtab2:
        # 테마 주요 종목에 대한 급등 히스토리 분석
        detail = st.session_state.theme_detail
        stocks_for_surge = detail.get("thema_comp_stk",[]) if isinstance(detail,dict) else []
        c_client_surge = st.session_state.kiwoom_client
        if stocks_for_surge:
            # 상위 등락률 종목 선택
            top_stk = sorted(stocks_for_surge, key=lambda s: -sf(s.get("flu_rt",0)))
            sel_nm_list = [s.get("stk_nm","-") for s in top_stk[:5]]
            surge_sel = st.selectbox("분석할 종목 선택", sel_nm_list, key=f"surge_sel_{gcd}")
            surge_stk = next((s for s in top_stk if s.get("stk_nm") == surge_sel), top_stk[0])
            render_surge_history(surge_stk.get("stk_cd",""), surge_sel, c_client_surge)
        else:
            st.info("먼저 상세보기로 구성 종목을 로드해주세요.")

    with dtab1:
        # ── 구성 종목 ─────────────────────────────────────────
        h1,h2,h3 = st.columns([2.5,1.2,0.6])
        with h1: st.markdown(f"<span style='font-size:13px;font-weight:700;color:{C['txt_pri']}'>📋 구성 종목</span>",
                             unsafe_allow_html=True)
        with h2:
            ss = st.selectbox("정렬",["등락률↑","등락률↓","거래량↑"],
                              label_visibility="collapsed", key="stk_sort")
        with h3:
            if st.button("🔄", use_container_width=True, key="stk_rel", help="새로고침"):
                load_theme_detail(theme); st.rerun()

        if not stocks:
            st.info("종목 데이터가 없습니다. 🔄를 눌러주세요."); return
        def sk(s):
            if ss=="등락률↑": return -sf(s.get("flu_rt",0))
            if ss=="등락률↓": return  sf(s.get("flu_rt",0))
            try: return -int(float(s.get("acc_trde_qty",0) or 0))
            except: return 0
        srt = sorted(stocks, key=sk)

        # 테이블 헤더
        hdr_clr = C['txt_muted']
        st.markdown(
            f"<div style='display:grid;grid-template-columns:2fr 1.1fr 1.1fr 1.2fr;"
            f"font-size:11px;color:{hdr_clr};font-weight:600;padding:2px 0 4px;"
            f"border-bottom:1px solid {C["divider"]}'>"
            f"<span>종목명</span><span>현재가</span><span>등락률</span><span>거래량</span></div>",
            unsafe_allow_html=True)

        # 종목 행 — 클릭 가능 버튼은 선택 종목만, 나머지는 순수 HTML로 초밀도
        for s in srt:
            flu    = s.get("flu_rt","0")
            clr2,arr2,_ = rate_info(flu)
            stk_nm = s.get("stk_nm","-"); stk_cd = s.get("stk_cd","-")
            sel    = st.session_state.selected_stock
            is_sel_stk = sel and sel["cd"] == stk_cd

            if is_sel_stk:
                # 선택된 종목: 버튼+컬럼 방식 유지
                rc = st.columns([2.2,1.1,1.1,1.2])
                with rc[0]:
                    if st.button(f"▶ {stk_nm}", key=f"stk_{gcd}_{stk_cd}",
                                 use_container_width=True, type="primary"):
                        st.session_state.selected_stock = None; st.rerun()
                rc[1].markdown(f"<span style='font-size:12px'>{fmt_prc(s.get('cur_prc','0'))}</span>", unsafe_allow_html=True)
                rc[2].markdown(f"<span style='color:{clr2};font-weight:700;font-size:12px'>{arr2} {format_rate(flu)}</span>", unsafe_allow_html=True)
                rc[3].markdown(f"<span style='font-size:11px'>{fmt_qty(s.get('acc_trde_qty','0'))}</span>", unsafe_allow_html=True)
            else:
                # 비선택 종목: 완전 HTML 한 줄 (버튼 없음 → 행 간격 최소화)
                rate_clr = clr2
                row_html = (
                    f"<div style='display:grid;grid-template-columns:2fr 1.1fr 1.1fr 1.2fr;"
                    f"font-size:12px;padding:5px 0;border-bottom:1px solid {C["divider"]};"
                    f"cursor:pointer;align-items:center' "
                    f"onclick="">"
                    f"<span style='font-weight:600;color:{C["txt_pri"]};white-space:nowrap;"
                    f"overflow:hidden;text-overflow:ellipsis'>{stk_nm} "
                    f"<span style='font-size:10px;color:{C["txt_muted"]}'>{stk_cd}</span></span>"
                    f"<span style='color:{C["txt_pri"]}'>{fmt_prc(s.get('cur_prc','0'))}</span>"
                    f"<span style='color:{rate_clr};font-weight:700'>{arr2} {format_rate(flu)}</span>"
                    f"<span style='color:{C["txt_sec"]};font-size:11px'>{fmt_qty(s.get('acc_trde_qty','0'))}</span>"
                    f"</div>"
                )
                # 클릭 이벤트: 버튼으로 트리거
                col_nm, col_rest = st.columns([2.2, 5])
                with col_nm:
                    if st.button(stk_nm, key=f"stk_{gcd}_{stk_cd}",
                                 use_container_width=True,
                                 help=f"{stk_cd} — 차트 보기"):
                        st.session_state.selected_stock = {"cd":stk_cd,"nm":stk_nm,"stk_data":s}
                        st.rerun()
                col_rest.markdown(
                    f"<div style='display:grid;grid-template-columns:1.1fr 1.1fr 1.2fr;"
                    f"font-size:12px;padding:6px 0;align-items:center'>"
                    f"<span style='color:{C["txt_pri"]}'>{fmt_prc(s.get('cur_prc','0'))}</span>"
                    f"<span style='color:{clr2};font-weight:700'>{arr2} {format_rate(flu)}</span>"
                    f"<span style='color:{C["txt_sec"]};font-size:11px'>{fmt_qty(s.get('acc_trde_qty','0'))}</span>"
                    f"</div>",
                    unsafe_allow_html=True)

        # 종목 차트 패널 (선택 시)
        if st.session_state.selected_stock:
            render_stock_panel()

        # 등락률 막대 차트
        if len(srt) > 1:
            rows2 = []
            for s in srt[:20]:
                try: rows2.append({"종목명":s.get("stk_nm",""),"등락률":float(s.get("flu_rt",0) or 0)})
                except: pass
            if rows2:
                df = pd.DataFrame(rows2).sort_values("등락률",ascending=True)
                fig = go.Figure(go.Bar(
                    x=df["등락률"],y=df["종목명"],orientation="h",
                    marker_color=["#ef4444" if v>=0 else "#3b82f6" for v in df["등락률"]],
                    text=[f"{v:+.2f}%" for v in df["등락률"]],
                    textposition="outside",cliponaxis=False))
                fig.update_layout(
                    height=max(200,len(df)*26),margin=dict(l=0,r=55,t=4,b=4),
                    xaxis=dict(zeroline=True,zerolinecolor="rgba(128,128,128,0.35)",zerolinewidth=1.5,
                               tickfont=dict(size=10,color=C['txt_muted'])),
                    yaxis=dict(title="",tickfont=dict(size=10,color=C['txt_sec'])),
                    plot_bgcolor="rgba(0,0,0,0)",paper_bgcolor="rgba(0,0,0,0)",
                    font=dict(family="Noto Sans KR,sans-serif",size=11,color=C['txt_sec']))
                st.markdown(f"<div style='margin-top:8px'></div>", unsafe_allow_html=True)
                st.plotly_chart(fig,use_container_width=True)

# ═══════════════════════════════════════════════════════════
# 카드뷰
# ═══════════════════════════════════════════════════════════
def render_card_view(themes):
    compact  = False
    selected = st.session_state.selected_theme
    if selected:
        col_cards, col_panel = st.columns([1.55, 1.0], gap="medium")
    else:
        col_cards = st.container(); col_panel = None

    with col_cards:
        c1,c2,c3,c4 = st.columns([2.4,1.3,1.1,0.6])
        with c1:
            st.markdown(
                f"<div style='font-size:16px;font-weight:700;color:{C['txt_pri']}'>📊 오늘의 주도테마</div>"
                f"<div style='font-size:11px;color:{C['txt_muted']}'>"
                f"{datetime.now().strftime('%Y-%m-%d')} · {min(len(themes),30)}개 테마</div>",
                unsafe_allow_html=True)
        with c2:
            if st.button("🤖 AI 분석", use_container_width=True, type="primary", key="card_ai"):
                bulk_ai(themes[:30]); st.rerun()
        with c3:
            if st.button("📥 종목 로드", use_container_width=True,
                         help="모든 카드 종목 일괄 로드", key="card_load"):
                load_all_stocks_batch(); st.rerun()
        with c4:
            if st.button("🔄", use_container_width=True, help="새로고침", key="card_ref"):
                load_theme_data(); st.rerun()

        st.markdown(f"<hr style='border-color:{C['divider']};margin:8px 0'>", unsafe_allow_html=True)

        n_cols = 5 if not selected else 4
        for row_s in range(0, min(len(themes),30), n_cols):
            row  = themes[row_s:row_s+n_cols]
            cols = st.columns(n_cols)
            for col,(abs_i,t) in zip(cols,enumerate(row,row_s+1)):
                gcd    = t.get("thema_grp_cd","")
                is_sel = (selected or {}).get("thema_grp_cd") == gcd
                with col:
                    html = card_html(t,abs_i,False)
                    if is_sel:
                        st.markdown(
                            f"<div style='border:2px solid #00C471;border-radius:18px;padding:2px'>{html}</div>",
                            unsafe_allow_html=True)
                    else:
                        st.markdown(html, unsafe_allow_html=True)
                    btn_lbl = "✕ 닫기" if is_sel else "📊 상세보기"
                    if st.button(btn_lbl, key=f"cv_{gcd}", use_container_width=True):
                        if is_sel:
                            st.session_state.selected_theme = None
                            st.session_state.ai_analysis    = ""
                            st.session_state.selected_stock = None
                        else:
                            load_theme_detail(t)
                        st.rerun()
            st.markdown("")

    # ★ 우측 패널
    if selected and col_panel:
        with col_panel:
            render_detail_panel()


# ═══════════════════════════════════════════════════════════
# 순위뷰
# ═══════════════════════════════════════════════════════════
def _rank_bulk_ai(data_list: list, tab_key: str):
    """순위 리스트 종목들 일괄 AI 요약 생성 (카드뷰 bulk_ai와 동일 방식)"""
    if not gemini_key: st.warning("Gemini API Key를 입력해주세요."); return
    today = datetime.now().strftime("%Y년 %m월 %d일")
    lines = "\n".join([
        f'코드={s.get("stk_cd","")}, 종목={s.get("stk_nm","")}, '
        f'등락률={s.get("flu_rt","0")}%, 현재가={s.get("cur_prc","0")}'
        for s in data_list[:30]
    ])
    prompt = (
        f"오늘은 {today}입니다. 한국 주식 전문 애널리스트로서 "
        "아래 종목들의 오늘 등락 이유·핵심 이슈·관련 테마를 각각 40자 이내로 작성하세요.\n"
        "반드시 아래 JSON만 출력(설명·마크다운 없이):\n"
        '{"코드": ["이슈A(이유+수혜)", "이슈B(정책·수급)", "이슈C(전망)"], ...}\n\n'
        f"종목 목록:\n{lines}"
    )
    with st.spinner("🤖 AI 요약 생성 중..."):
        try:
            genai.configure(api_key=gemini_key)
            resp = genai.GenerativeModel(st.session_state.gemini_model_id).generate_content(prompt)
            import re as _re, json as _json
            m = _re.search(r'\{.*\}', resp.text, _re.DOTALL)
            if m:
                data = _json.loads(m.group())
                def to_blt(v):
                    if isinstance(v, list):
                        return " · ".join(v)
                    parts = [p.strip() for p in _re.split(r'\s*[0-9]+\.', str(v)) if p.strip()]
                    return " · ".join(parts) if len(parts) > 1 else str(v)
                existing = st.session_state.rank_summaries.copy()
                existing.update({str(k): to_blt(v) for k,v in data.items()})
                st.session_state.rank_summaries = existing
                st.session_state.rank_last_tab = tab_key
                st.success(f"✅ {len(data)}개 종목 요약 완료!")
                st.rerun()
            else:
                st.error("JSON 파싱 실패.")
        except Exception as e:
            if "429" in str(e): st.error("⚠️ 할당량 초과(429).")
            else: st.error(f"AI 오류: {e}")


def render_rank_view():
    """순위뷰 — HTML 컴팩트 리스트 + AI 요약 + 우측 상세패널"""
    C_pri = C["txt_pri"]; C_sec = C["txt_sec"]
    C_mut = C["txt_muted"]; C_div = C["divider"]
    BG    = C["card_bg"]

    c = st.session_state.kiwoom_client
    if not c:
        st.info("먼저 키움 API에 연결해주세요."); return

    summaries = st.session_state.rank_summaries
    sel       = st.session_state.rank_selected

    # ── 필터 + AI 버튼 바 ───────────────────────────────────
    fc1,fc2,fc3 = st.columns([2.2, 0.9, 0.9])
    with fc1:
        st.markdown(f"<div style='font-size:15px;font-weight:700;color:{C_pri}'>📊 시장 순위</div>",
                    unsafe_allow_html=True)
    with fc2:
        mrkt = st.selectbox("시장", ["000","001","101"],
            format_func=lambda x:{"000":"전체","001":"코스피","101":"코스닥"}[x],
            key="rank_mrkt", label_visibility="collapsed")
    with fc3:
        stex = st.selectbox("거래소", ["3","1","2"],
            format_func=lambda x:{"1":"KRX","2":"NXT","3":"통합"}[x],
            key="rank_stex", label_visibility="collapsed")

    # ── 2컬럼 ─────────────────────────────────────────────
    if sel:
        col_list, col_detail = st.columns([1.0, 1.05], gap="medium")
    else:
        col_list = st.container(); col_detail = None

    # ── 컴팩트 행 HTML 생성 (버튼 없이 순수 HTML) ──────────
    def row_html(i, s, qty_key="now_trde_qty", show_extra=None):
        cd   = s.get("stk_cd",""); nm = s.get("stk_nm","-")
        prc  = fmt_prc(s.get("cur_prc","0"))
        flu  = s.get("flu_rt","0")
        qty  = fmt_qty(s.get(qty_key,"0"))
        clr,arr,_ = rate_info(flu)
        summary = summaries.get(str(cd),"")

        # 순위 색
        ri_colors = ["#ef4444","#f97316","#fbbf24"]
        ri_bg = ri_colors[i] if i < 3 else "rgba(128,128,128,0.15)"
        ri_tc = "#fff" if i < 3 else C_sec

        is_sel = sel and sel.get("cd") == cd
        row_bg = "rgba(0,196,113,0.08)" if is_sel else "transparent"
        row_bdr = f"1px solid rgba(0,196,113,0.35)" if is_sel else f"1px solid {C_div}"

        extra_html = ""
        if show_extra:
            for ek, ev in show_extra:
                extra_html += f"<span style='font-size:11px;color:{C_sec};margin-left:8px'>{ev(s.get(ek,'0'))}</span>"

        summary_html = ""
        if summary:
            summary_html = (
                f"<div style='font-size:10.5px;color:{C_sec};margin-top:2px;"
                f"white-space:nowrap;overflow:hidden;text-overflow:ellipsis'>"
                f"💡 {summary}</div>"
            )

        return f"""
<div data-cd="{cd}" style="background:{row_bg};border-bottom:{row_bdr};
padding:7px 6px;cursor:pointer;transition:background 0.1s">
  <div style="display:flex;align-items:center;gap:6px">
    <span style="background:{ri_bg};color:{ri_tc};font-size:10px;font-weight:700;
      padding:1px 5px;border-radius:8px;flex-shrink:0">{i+1}</span>
    <div style="flex:1;min-width:0">
      <div style="display:flex;align-items:baseline;gap:6px;flex-wrap:nowrap">
        <span style="font-size:13px;font-weight:700;color:{C_pri};
          white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:90px">{nm}</span>
        <span style="font-size:10px;color:{C_mut};flex-shrink:0">{cd}</span>
        <span style="margin-left:auto;font-size:13px;font-weight:700;color:{clr};flex-shrink:0">{arr}{format_rate(flu)}</span>
        <span style="font-size:12px;color:{C_pri};flex-shrink:0">{prc}</span>
        <span style="font-size:11px;color:{C_sec};flex-shrink:0">{qty}{extra_html}</span>
      </div>
      {summary_html}
    </div>
  </div>
</div>"""

    # ── 클릭 버튼 (투명 오버레이 대신 각 행에 Streamlit 버튼 1개) ──
    def clickable_rows(tab_prefix, data_list, ai_key, qty_key="now_trde_qty", show_extra=None):
        # AI 요약 버튼
        if st.button(f"🤖 AI 요약 생성 (상위 30개)", key=f"ai_{tab_prefix}",
                     use_container_width=True):
            _rank_bulk_ai(data_list[:30], tab_prefix)

        if not data_list: st.info("데이터 없음"); return

        for i, s in enumerate(data_list[:50]):
            cd  = s.get("stk_cd",""); nm = s.get("stk_nm","-")
            flu = s.get("flu_rt","0")
            clr,arr,_ = rate_info(flu)
            is_sel = sel and sel.get("cd") == cd
            summary = summaries.get(str(cd),"")

            ri_colors = ["#ef4444","#f97316","#fbbf24"]
            ri_bg = ri_colors[i] if i < 3 else "rgba(128,128,128,0.15)"
            ri_tc = "#fff" if i < 3 else C_sec

            # 한 행 = 3컬럼 [뱃지+종목명 / 등락률+현재가+거래량 / AI요약]
            row_bg  = f"background:rgba(0,196,113,0.07);border-radius:6px" if is_sel else ""
            c1, c2, c3 = st.columns([1.6, 2.0, 4.2])

            with c1:
                # 순위 뱃지 + 종목명(말줄임표) + 클릭 버튼
                ri_colors2 = ["#ef4444","#f97316","#fbbf24"]
                ri_bg2 = ri_colors2[i] if i < 3 else "rgba(128,128,128,0.18)"
                ri_tc2 = "#fff" if i < 3 else C_sec
                badge_span = f"<span style='background:{ri_bg2};color:{ri_tc2};font-size:10px;font-weight:700;padding:1px 5px;border-radius:8px;margin-right:4px'>{i+1}</span>"
                nm_span = f"<span style='font-size:12px;font-weight:600;color:{C_pri};white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:120px;display:inline-block;vertical-align:middle'>{nm}</span>"
                st.markdown(f"<div style='display:flex;align-items:center;gap:2px;padding:2px 0'>{badge_span}{nm_span}<span style='font-size:9px;color:{C_mut};margin-left:3px'>{cd}</span></div>", unsafe_allow_html=True)
                btn_lbl  = "✕ 닫기" if is_sel else "▶ 보기"
                btn_type = "primary" if is_sel else "secondary"
                if st.button(btn_lbl, key=f"rk_{tab_prefix}_{cd}_{i}",
                             use_container_width=True, type=btn_type,
                             help=f"{nm} ({cd}) 클릭하면 차트·AI분석"):
                    if is_sel:
                        st.session_state.rank_selected = None
                        st.session_state.rank_ai       = ""
                    else:
                        st.session_state.rank_selected = {
                            "cd":cd, "nm":nm,
                            "flu_rt": flu,
                            "cur_prc": s.get("cur_prc","0"),
                        }
                        st.session_state.rank_ai = ""
                    st.rerun()

            with c2:
                qty_val = fmt_qty(s.get(qty_key,"0"))
                prc_val = fmt_prc(s.get("cur_prc","0"))
                # 거래대금 extra
                extra_str = ""
                if show_extra:
                    for ek, ev in show_extra:
                        try:
                            v = s.get(ek,"0")
                            a = int(float(str(v).replace(",","") or 0))
                            extra_str = f" · {a//100000000}억" if a>=100000000 else f" · {a//10000}만"
                        except: pass
                st.markdown(
                    f"<div style='padding:4px 0'>"
                    f"<span style='color:{clr};font-weight:700;font-size:13px'>{arr}{format_rate(flu)}</span>"
                    f"&nbsp;<span style='font-size:12px;color:{C_pri}'>{prc_val}</span>"
                    f"<br><span style='font-size:11px;color:{C_sec}'>{qty_val}{extra_str}</span></div>",
                    unsafe_allow_html=True)

            with c3:
                if summary:
                    # summary는 "이슈A · 이슈B · 이슈C" 형태 → 줄바꿈 표시
                    parts = [p.strip() for p in summary.split(" · ") if p.strip()]
                    items_html = "".join([f"<div style='margin-bottom:2px'>• {p}</div>" for p in parts]) if parts else summary
                    st.markdown(
                        f"<div style='font-size:11.5px;color:{C_sec};padding:3px 0 3px 8px;"
                        f"line-height:1.6;border-left:2px solid rgba(0,196,113,0.5)'>"
                        f"{items_html}</div>",
                        unsafe_allow_html=True)
                else:
                    st.markdown(
                        f"<div style='font-size:10.5px;color:{C_mut};padding:4px 0;opacity:0.4'>"
                        f"← 🤖 AI 요약 버튼 클릭</div>",
                        unsafe_allow_html=True)

            st.markdown(f"<hr style='border-color:{C_div};margin:1px 0'>", unsafe_allow_html=True)

    # ══ 리스트 컬럼 ════════════════════════════════════════
    with col_list:
        tab1,tab2,tab3,tab4 = st.tabs([
            "🔺 등락률", "📦 거래량", "💰 거래대금", "🌐 외국인·기관",
        ])

        with tab1:
            lc, rc_col = st.columns(2)
            with lc:
                st.markdown(f"<div style='font-size:12px;font-weight:600;color:{C_mut};margin-bottom:4px'>🔺 상승률 Top 50</div>", unsafe_allow_html=True)
                with st.spinner("로딩 중..."): data_up = c.get_top_rate(mrkt_tp=mrkt, stex_tp=stex)
                clickable_rows("up", data_up, "up")
            with rc_col:
                st.markdown(f"<div style='font-size:12px;font-weight:600;color:{C_mut};margin-bottom:4px'>🔻 하락률 Top 50</div>", unsafe_allow_html=True)
                with st.spinner("로딩 중..."): data_dn = c.get_top_rate(mrkt_tp=mrkt, stex_tp=stex, sort_tp="3")
                clickable_rows("dn", data_dn, "dn")

        with tab2:
            with st.spinner("로딩 중..."): data_vol = c.get_top_volume(mrkt_tp=mrkt, stex_tp=stex)
            clickable_rows("vol", data_vol, "vol", qty_key="trde_qty",
                           show_extra=[("trde_amt", lambda v: v)])

        with tab3:
            with st.spinner("로딩 중..."): data_tv = c.get_top_trading_value(mrkt_tp=mrkt, stex_tp=stex)
            clickable_rows("tv", data_tv, "tv", qty_key="now_trde_qty",
                           show_extra=[("trde_prica", lambda v: v)])

        with tab4:
            with st.spinner("로딩 중..."): data_fi = c.get_foreign_inst_trade(mrkt_tp=mrkt, stex_tp="1")
            if not data_fi:
                st.info("데이터 없음 (KRX만 지원)")
            else:
                # ── 종목정보 일괄 로드 버튼 (전체 너비, 컬럼 분리 전) ──────
                fi_all_cds_for = list({s.get("for_netprps_stk_cd","") for s in data_fi if s.get("for_netprps_stk_cd")})
                fi_all_cds_org = list({s.get("orgn_netprps_stk_cd","") for s in data_fi if s.get("orgn_netprps_stk_cd")})
                all_fi_cds = list(set(fi_all_cds_for + fi_all_cds_org))[:50]

                load_c1, load_c2 = st.columns([1.5, 1])
                with load_c1:
                    if st.button("📡 종목 현재가·등락률 로드", use_container_width=True,
                                 key="fi_load_info",
                                 help="외국인·기관 종목의 현재가·등락률을 키움 API(ka10095)로 가져옵니다"):
                        with st.spinner("종목 정보 로딩 중..."):
                            info = c.get_stocks_info(all_fi_cds)
                            st.session_state.fi_stock_info = info
                        st.rerun()
                with load_c2:
                    loaded_cnt = len(st.session_state.fi_stock_info)
                    if loaded_cnt > 0:
                        st.markdown(f"<div style='font-size:12px;color:#22c55e;padding:6px 0'>✅ {loaded_cnt}개 종목 로드됨</div>",
                                    unsafe_allow_html=True)
                    else:
                        st.markdown(f"<div style='font-size:12px;color:{C_mut};padding:6px 0;opacity:0.6'>← 버튼을 눌러 현재가를 불러오세요</div>",
                                    unsafe_allow_html=True)
                st.markdown(f"<hr style='border-color:{C_div};margin:4px 0 8px'>", unsafe_allow_html=True)
                fi_stock_cache = st.session_state.fi_stock_info

                # ── 외국인 / 기관 2컬럼 (로드 버튼 아래) ──────────────────
                fi_col2, inst_col2 = st.columns(2)
                def fi_side(col_obj, prefix, nm_k, cd_k, amt_k, qty_k, title):
                    with col_obj:
                        st.markdown(
                            f"<div style='font-size:12px;font-weight:600;color:{C_mut};margin-bottom:4px'>{title}</div>",
                            unsafe_allow_html=True)

                        # AI 요약 버튼
                        fi_data_for_ai = []
                        for s in data_fi[:30]:
                            nm_v = s.get(nm_k,"-"); cd_v = s.get(cd_k,"")
                            amt_v = s.get(amt_k,"0")
                            try: av = float(str(amt_v).replace(",",""))
                            except: av = 0
                            fi_data_for_ai.append({
                                "stk_cd": cd_v, "stk_nm": nm_v,
                                "flu_rt": f"{'+' if av>0 else ''}{av:.0f}",
                                "cur_prc": amt_v,
                            })
                        if st.button(f"🤖 AI 요약 생성 (상위 30개)", key=f"ai_{prefix}",
                                     use_container_width=True):
                            _rank_bulk_ai(fi_data_for_ai, prefix)

                        for i, s in enumerate(data_fi[:50]):
                            nm2  = s.get(nm_k, "-")
                            cd2  = s.get(cd_k, "")
                            amt2 = s.get(amt_k, "0")
                            qty2 = s.get(qty_k, "0")
                            try: av2 = float(str(amt2).replace(",",""))
                            except: av2 = 0
                            amt_clr  = "#ef4444" if av2 > 0 else "#3b82f6"
                            amt_arr  = "▲" if av2 > 0 else "▼" if av2 < 0 else "─"
                            is_sel2  = sel and sel.get("cd") == cd2
                            summary2 = summaries.get(str(cd2), "")

                            ri_bg2 = (["#ef4444","#f97316","#fbbf24"][i]
                                      if i < 3 else "rgba(128,128,128,0.15)")
                            ri_tc2 = "#fff" if i < 3 else C_sec

                            c_a, c_b, c_c = st.columns([1.6, 2.0, 2.8])

                            with c_a:
                                # 순위 뱃지 + 종목명(말줄임)
                                badge = (f"<span style='background:{ri_bg2};color:{ri_tc2};"
                                         f"font-size:10px;font-weight:700;padding:1px 5px;"
                                         f"border-radius:8px;margin-right:4px'>{i+1}</span>")
                                nm_disp = nm2[:10] + ("…" if len(nm2)>10 else "")
                                st.markdown(
                                    f"<div style='font-size:12px;font-weight:600;color:{C_pri};"
                                    f"padding:2px 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis'>"
                                    f"{badge}{nm_disp}</div>"
                                    f"<div style='font-size:10px;color:{C_mut}'>{cd2}</div>",
                                    unsafe_allow_html=True)
                                btn_lbl = "✕ 닫기" if is_sel2 else "▶ 보기"
                                if st.button(btn_lbl,
                                             key=f"rk_{prefix}_{cd2}_{i}",
                                             use_container_width=True,
                                             type="primary" if is_sel2 else "secondary"):
                                    if is_sel2:
                                        st.session_state.rank_selected = None
                                        st.session_state.rank_ai = ""
                                    else:
                                        stk_sel_info = fi_stock_cache.get(cd2, {})
                                        st.session_state.rank_selected = {
                                            "cd": cd2, "nm": nm2,
                                            "flu_rt": stk_sel_info.get("flu_rt","0"),
                                            "cur_prc": stk_sel_info.get("cur_prc","0"),
                                        }
                                        st.session_state.rank_ai = ""
                                    st.rerun()

                            with c_b:
                                # 순매수 금액(천만) / 수량(천)
                                try: amt_fmt = f"{abs(int(float(str(amt2).replace(',',''))))//10000}만"
                                except: amt_fmt = str(amt2)
                                try: qty_fmt = f"{int(float(str(qty2).replace(',','')))//1000}천주"
                                except: qty_fmt = str(qty2)
                                # 종목정보 캐시에서 현재가·등락률 가져오기
                                stk_info2 = fi_stock_cache.get(cd2, {})
                                cur2 = stk_info2.get("cur_prc","")
                                flr2 = stk_info2.get("flu_rt","")
                                flr_clr2,flr_arr2,_ = rate_info(flr2) if flr2 else ("#888","─",None)
                                prc_str = fmt_prc(cur2) if cur2 else ""
                                flr_str = f"{flr_arr2}{format_rate(flr2)}" if flr2 else ""
                                st.markdown(
                                    f"<div style='padding:3px 0'>"
                                    f"<span style='font-size:13px;color:{amt_clr};font-weight:700'>"
                                    f"{amt_arr} {amt_fmt}</span>"
                                    + (f"&nbsp;<span style='font-size:12px;color:{C_pri}'>{prc_str}</span>" if prc_str else "")
                                    + (f"&nbsp;<span style='font-size:12px;color:{flr_clr2};font-weight:700'>{flr_str}</span>" if flr_str else "")
                                    + f"<br><span style='font-size:11px;color:{C_sec}'>순매수 수량 {qty_fmt}</span>"
                                    f"</div>",
                                    unsafe_allow_html=True)

                            with c_c:
                                if summary2:
                                    parts2 = [p.strip() for p in summary2.split(" · ") if p.strip()]
                                    items2 = "".join([f"<div style='margin-bottom:2px'>• {p}</div>" for p in parts2]) if parts2 else summary2
                                    st.markdown(
                                        f"<div style='font-size:11px;color:{C_sec};padding:3px 0 3px 6px;"
                                        f"line-height:1.55;border-left:2px solid rgba(59,130,246,0.4)'>"
                                        f"{items2}</div>",
                                        unsafe_allow_html=True)
                                else:
                                    st.markdown(
                                        f"<div style='font-size:10px;color:{C_mut};padding:4px 0;opacity:0.4'>"
                                        f"← 🤖 AI 요약 버튼 클릭</div>",
                                        unsafe_allow_html=True)

                            st.markdown(f"<hr style='border-color:{C_div};margin:1px 0'>",
                                        unsafe_allow_html=True)

                fi_side(fi_col2,   "fi",  "for_netprps_stk_nm",  "for_netprps_stk_cd",
                        "for_netprps_amt",  "for_netprps_qty",  "🌐 외국인 순매수 Top 50")
                fi_side(inst_col2, "org", "orgn_netprps_stk_nm", "orgn_netprps_stk_cd",
                        "orgn_netprps_amt", "orgn_netprps_qty", "🏢 기관 순매수 Top 50")

    # ══ 상세 패널 (우측) ══════════════════════════════════
    if sel and col_detail:
        with col_detail:
            _render_rank_detail(sel, c)

# ═══════════════════════════════════════════════════════════
# 종목 검색뷰
# ═══════════════════════════════════════════════════════════
def render_search_view():
    """종목명/코드 검색 → 차트·현재가·AI 모멘텀 분석"""
    C_pri = C["txt_pri"]; C_sec = C["txt_sec"]
    C_mut = C["txt_muted"]; C_div = C["divider"]

    c = st.session_state.kiwoom_client
    if not c:
        st.info("먼저 사이드바에서 키움 API에 연결해주세요."); return

    # ── 전종목 리스트 로드 (최초 1회 캐싱) ──────────────────
    if not st.session_state.stock_list:
        with st.spinner("📡 전종목 리스트 로딩 중..."):
            kospi  = c.get_stock_list("0")
            kosdaq = c.get_stock_list("10")
            st.session_state.stock_list = kospi + kosdaq

    all_stocks = st.session_state.stock_list

    # ── 검색 헤더 ───────────────────────────────────────────
    st.markdown(
        f"<div style='font-size:16px;font-weight:700;color:{C_pri};margin-bottom:8px'>🔍 종목 검색</div>",
        unsafe_allow_html=True)

    # ── 검색 입력 ───────────────────────────────────────────
    sc1, sc2 = st.columns([3, 1])
    with sc1:
        query = st.text_input("종목명 또는 코드 입력", placeholder="예: 삼성전자, 005930, 카카오...",
                              label_visibility="collapsed", key="search_query")
    with sc2:
        if st.button("🔄 종목 목록 새로고침", use_container_width=True, key="search_refresh"):
            st.session_state.stock_list = []
            st.rerun()

    # ── 검색 결과 ───────────────────────────────────────────
    sel = st.session_state.search_selected

    if query and len(query) >= 1:
        q = query.strip().lower()
        # 코드(숫자) 또는 이름으로 검색
        results = [s for s in all_stocks
                   if q in s.get("name","").lower() or q in s.get("code","").lower()][:20]
    else:
        results = []

    # ── 2컬럼: 검색결과 목록(좌) + 상세패널(우) ─────────────
    if sel:
        col_l, col_r = st.columns([1, 1.4], gap="medium")
    else:
        col_l = st.container(); col_r = None

    with col_l:
        if query and not results:
            st.warning(f"'{query}' 검색 결과가 없습니다.")
        elif results:
            st.markdown(
                f"<div style='font-size:12px;color:{C_mut};margin-bottom:6px'>"
                f"검색 결과 {len(results)}개</div>",
                unsafe_allow_html=True)

            # 헤더
            hc = st.columns([2.5, 1.2, 1.2, 1.5])
            for col, lbl in zip(hc, ["종목명", "시장", "업종", ""]):
                col.markdown(
                    f"<span style='font-size:11px;color:{C_mut};font-weight:600'>{lbl}</span>",
                    unsafe_allow_html=True)
            st.markdown(f"<hr style='border-color:{C_div};margin:2px 0 4px'>", unsafe_allow_html=True)

            for s in results:
                cd  = s.get("code",""); nm = s.get("name","-")
                mkt = s.get("marketName",""); up = s.get("upName","")
                is_sel = sel and sel.get("cd") == cd

                rc = st.columns([2.5, 1.2, 1.2, 1.5])
                rc[0].markdown(
                    f"<div style='padding:2px 0'>"
                    f"<span style='font-size:13px;font-weight:600;color:{C_pri}'>{nm}</span>"
                    f"<br><span style='font-size:10px;color:{C_mut}'>{cd}</span></div>",
                    unsafe_allow_html=True)
                rc[1].markdown(
                    f"<span style='font-size:12px;color:{C_sec}'>{mkt}</span>",
                    unsafe_allow_html=True)
                rc[2].markdown(
                    f"<span style='font-size:11px;color:{C_mut};white-space:nowrap;"
                    f"overflow:hidden;text-overflow:ellipsis;display:block;max-width:90px'>{up}</span>",
                    unsafe_allow_html=True)
                with rc[3]:
                    btn_lbl  = "✕ 닫기" if is_sel else "📊 분석"
                    btn_type = "primary" if is_sel else "secondary"
                    if st.button(btn_lbl, key=f"srch_{cd}",
                                 use_container_width=True, type=btn_type):
                        if is_sel:
                            st.session_state.search_selected = None
                            st.session_state.search_ai = ""
                        else:
                            st.session_state.search_selected = {"cd":cd,"nm":nm}
                            st.session_state.search_ai = ""
                        st.rerun()
                st.markdown(f"<hr style='border-color:{C_div};margin:1px 0'>", unsafe_allow_html=True)
        else:
            st.markdown(
                f"<div style='text-align:center;padding:40px 0;color:{C_mut};font-size:14px'>"
                f"종목명 또는 코드를 입력하세요.<br>"
                f"<span style='font-size:12px;opacity:0.6'>예: 삼성전자, 카카오, 035720</span></div>",
                unsafe_allow_html=True)

    # ── 우측 상세 패널 ──────────────────────────────────
    if sel and col_r:
        with col_r:
            _render_search_detail(sel, c)


def _render_search_detail(sel: dict, c_client):
    """종목 검색 상세 — 현재가·차트·AI 분석"""
    C_pri = C["txt_pri"]; C_sec = C["txt_sec"]
    C_mut = C["txt_muted"]; C_div = C["divider"]

    stk_cd = sel["cd"]; stk_nm = sel["nm"]

    # 현재가 정보 로드
    with st.spinner("현재가 로딩 중..."):
        info_map = c_client.get_stocks_info([stk_cd])
    info = info_map.get(stk_cd, {})

    cur_prc = info.get("cur_prc","0")
    flu_rt  = info.get("flu_rt","0")
    pred_pre = info.get("pred_pre","0")
    trde_qty = info.get("trde_qty","0")
    trde_prica = info.get("trde_prica","0")

    clr, arr, _ = rate_info(flu_rt)

    # 종목 헤더
    st.markdown(
        f"<div style='font-size:17px;font-weight:800;color:{C_pri};margin-bottom:6px'>"
        f"{stk_nm} "
        f"<span style='font-size:12px;color:{C_mut};font-weight:400'>{stk_cd}</span>"
        f"&nbsp;<span style='color:{clr}'>{arr} {format_rate(flu_rt)}</span></div>",
        unsafe_allow_html=True)

    # 핵심 지표 4개
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("현재가",   fmt_prc(cur_prc))
    m2.metric("전일대비", fmt_prc(pred_pre))
    m3.metric("거래량",   fmt_qty(trde_qty))
    try:
        tv = int(float(str(trde_prica).replace(",","")))
        tv_str = f"{tv//100000000}억" if tv >= 100000000 else f"{tv//10000}만"
    except: tv_str = "-"
    m4.metric("거래대금", tv_str)

    st.markdown(f"<hr style='border-color:{C_div};margin:6px 0'>", unsafe_allow_html=True)

    # 차트 탭 + 급등 히스토리
    ct1, ct2, ct3, ct4 = st.tabs(["📊 분봉(3분)", "📅 일봉", "📆 월봉", "🔥 급등 히스토리"])
    with ct1:
        with st.spinner("분봉 로딩 중..."):
            rows = c_client.get_minute_chart(stk_cd, tic_scope="3")
        fig = make_candle_fig(rows, "cntr_tm", f"{stk_nm} — 3분봉")
        if fig: st.plotly_chart(fig, use_container_width=True)
        else:   st.info("분봉 데이터가 없습니다.")
    with ct2:
        with st.spinner("일봉 로딩 중..."):
            rows = c_client.get_daily_chart(stk_cd)
        fig = make_candle_fig(rows, "dt", f"{stk_nm} — 일봉")
        if fig: st.plotly_chart(fig, use_container_width=True)
        else:   st.info("일봉 데이터가 없습니다.")
    with ct3:
        with st.spinner("월봉 로딩 중..."):
            rows = c_client.get_monthly_chart(stk_cd)
        fig = make_candle_fig(rows, "dt", f"{stk_nm} — 월봉")
        if fig: st.plotly_chart(fig, use_container_width=True)
        else:   st.info("월봉 데이터가 없습니다.")
    with ct4:
        render_surge_history(stk_cd, stk_nm, c_client)

    st.markdown(f"<hr style='border-color:{C_div};margin:6px 0'>", unsafe_allow_html=True)

    # AI 모멘텀 분석
    st.markdown(
        f"<span style='font-size:13px;font-weight:700;color:{C_pri}'>🤖 AI 모멘텀 분석</span>",
        unsafe_allow_html=True)

    if st.button("▶ AI 분석 실행", use_container_width=True, type="primary", key="search_ai_run"):
        if not gemini_key:
            st.warning("Gemini API Key를 사이드바에 입력해주세요.")
        else:
            today_s = datetime.now().strftime("%Y년 %m월 %d일")
            prompt = f"""오늘은 {today_s}입니다. 한국 주식시장 전문 애널리스트입니다.

종목: {stk_nm}({stk_cd}) | 현재가: {fmt_prc(cur_prc)} | 등락률: {format_rate(flu_rt)} | 거래량: {fmt_qty(trde_qty)}

다음 항목으로 분석해주세요:
1. **📌 오늘 주가 동향 이유** (상승/하락 원인 핵심 2~3가지)
2. **🔥 모멘텀 강도** (약함/보통/강함/매우강함 + 근거)
3. **📰 관련 이슈·테마** (최신 경제·정책·산업 흐름, 속한 테마)
4. **⚠️ 투자 주의사항** (리스크 1~2가지)

간결하고 실전적으로 작성해주세요."""
            try:
                genai.configure(api_key=gemini_key)
                model = genai.GenerativeModel(st.session_state.gemini_model_id)
                ph = st.empty(); full = ""
                for chunk in model.generate_content(prompt, stream=True):
                    if chunk.text:
                        full += chunk.text
                        ph.markdown(f'<div class="ai-box">{full}▌</div>', unsafe_allow_html=True)
                ph.empty()
                st.session_state.search_ai = full
                st.rerun()
            except Exception as e:
                if "429" in str(e): st.error("⚠️ 할당량 초과(429).")
                else: st.error(f"AI 오류: {e}")

    if st.session_state.search_ai:
        st.markdown(
            f'<div class="ai-box" style="margin-top:6px;max-height:400px;overflow-y:auto">'
            f'{st.session_state.search_ai}</div>',
            unsafe_allow_html=True)
    else:
        st.markdown(
            f"<div style='text-align:center;padding:10px;color:{C_mut};font-size:12px'>"
            f"위 버튼을 눌러 AI 분석을 실행하세요.</div>",
            unsafe_allow_html=True)


def _render_rank_detail(sel: dict, c_client):
    """순위뷰 우측 — 차트 + AI 모멘텀 분석"""
    C_pri = C["txt_pri"]; C_sec = C["txt_sec"]
    C_mut = C["txt_muted"]; C_div = C["divider"]

    stk_cd = sel["cd"]; stk_nm = sel["nm"]
    flu_rt = sel.get("flu_rt","0")
    clr,arr,_ = rate_info(flu_rt)

    st.markdown(
        f"<div style='font-size:16px;font-weight:800;color:{C_pri};margin-bottom:6px'>"
        f"{stk_nm} <span style='font-size:13px;color:{C_mut}'>{stk_cd}</span>"
        f"&nbsp;<span style='color:{clr}'>{arr} {format_rate(flu_rt)}</span></div>",
        unsafe_allow_html=True)
    st.markdown(f"<hr style='border-color:{C_div};margin:4px 0 8px'>", unsafe_allow_html=True)

    # ── 차트 탭 ─────────────────────────────────────────────
    ct1, ct2, ct3 = st.tabs(["📊 분봉(3분)", "📅 일봉", "📆 월봉"])
    with ct1:
        with st.spinner("분봉 로딩 중..."):
            rows = c_client.get_minute_chart(stk_cd, tic_scope="3") if c_client else []
        fig = make_candle_fig(rows, "cntr_tm", f"{stk_nm} — 3분봉")
        if fig: st.plotly_chart(fig, use_container_width=True)
        else:   st.info("분봉 데이터가 없습니다.")
    with ct2:
        with st.spinner("일봉 로딩 중..."):
            rows = c_client.get_daily_chart(stk_cd) if c_client else []
        fig = make_candle_fig(rows, "dt", f"{stk_nm} — 일봉")
        if fig: st.plotly_chart(fig, use_container_width=True)
        else:   st.info("일봉 데이터가 없습니다.")
    with ct3:
        with st.spinner("월봉 로딩 중..."):
            rows = c_client.get_monthly_chart(stk_cd) if c_client else []
        fig = make_candle_fig(rows, "dt", f"{stk_nm} — 월봉")
        if fig: st.plotly_chart(fig, use_container_width=True)
        else:   st.info("월봉 데이터가 없습니다.")

    # ── AI 모멘텀 분석 ───────────────────────────────────────
    st.markdown(f"<hr style='border-color:{C_div};margin:6px 0'>", unsafe_allow_html=True)
    st.markdown(
        f"<span style='font-size:13px;font-weight:700;color:{C_pri}'>🤖 AI 모멘텀 분석</span>",
        unsafe_allow_html=True)

    if st.button("▶ AI 분석 실행", use_container_width=True, type="primary", key="rank_ai_run"):
        if not gemini_key:
            st.warning("Gemini API Key를 사이드바에 입력해주세요.")
        else:
            today_s = datetime.now().strftime("%Y년 %m월 %d일")
            prompt = f"""오늘은 {today_s}입니다. 한국 주식시장 전문 애널리스트입니다.

종목: {stk_nm}({stk_cd}) | 오늘 등락률: {flu_rt}%

다음 항목으로 분석해주세요:
1. **📌 상승/하락 이유** (핵심 2~3가지, 구체적으로)
2. **🔥 모멘텀 강도** (약함/보통/강함/매우강함 + 근거)
3. **📰 관련 이슈** (최신 경제·정책·산업 흐름)
4. **⚠️ 투자 주의사항** (리스크 1~2가지)

간결하고 실전적으로 작성해주세요."""
            try:
                genai.configure(api_key=gemini_key)
                model = genai.GenerativeModel(st.session_state.gemini_model_id)
                ph = st.empty(); full = ""
                for chunk in model.generate_content(prompt, stream=True):
                    if chunk.text:
                        full += chunk.text
                        ph.markdown(f'<div class="ai-box">{full}▌</div>', unsafe_allow_html=True)
                ph.empty()
                st.session_state.rank_ai = full
                st.rerun()
            except Exception as e:
                if "429" in str(e): st.error("⚠️ 할당량 초과(429).")
                else: st.error(f"AI 오류: {e}")

    if st.session_state.rank_ai:
        st.markdown(
            f'<div class="ai-box" style="margin-top:6px;max-height:380px;overflow-y:auto">'
            f'{st.session_state.rank_ai}</div>',
            unsafe_allow_html=True)
    else:
        st.markdown(
            f"<div style='text-align:center;padding:10px;color:{C_mut};font-size:12px'>"
            f"위 버튼을 눌러 AI 분석을 실행하세요.</div>",
            unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# 리스트뷰
# ═══════════════════════════════════════════════════════════
def render_list_view(themes):
    col_left,col_right = st.columns([1,1.6],gap="large")

    with col_left:
        st.markdown(f"<div class='sec-title' style='margin-bottom:8px'>🏆 테마 랭킹</div>",
                    unsafe_allow_html=True)
        sq = st.text_input("🔍 검색", placeholder="테마명...", key="lv_sq")
        filtered = [t for t in themes if sq.lower() in t.get("thema_nm","").lower()] if sq else themes
        tab_all,tab_up,tab_dn = st.tabs(["전체","🔺 상승","🔻 하락"])

        def draw_list(subset,pfx):
            if not subset: st.info("해당 테마 없음"); return
            for i,t in enumerate(subset[:30]):
                gcd = t.get("thema_grp_cd",f"x{i}")
                nm  = t.get("thema_nm","")
                fr  = t.get("flu_rt","0")
                rs  = t.get("rising_stk_num","0")
                tt  = t.get("stk_num","0")
                is_sel = (st.session_state.selected_theme or {}).get("thema_grp_cd") == gcd
                clr2,arr2,_ = rate_info(fr)
                rank  = "🥇" if i==0 else "🥈" if i==1 else "🥉" if i==2 else f"{i+1}."
                label = f"{'▶ ' if is_sel else ''}{rank} {nm}  |  {arr2} {format_rate(fr)}  |  상승 {rs}/{tt}"
                if st.button(label, key=f"lb_{pfx}_{gcd}", use_container_width=True):
                    load_theme_detail(t); st.rerun()
                if is_sel:
                    dc,_,_ = rate_info(t.get("dt_prft_rt","0"))
                    st.markdown(
                        f"<div style='font-size:11px;color:{C['txt_muted']};padding:0 8px 5px'>"
                        f"주요종목: {t.get('main_stk','')} | 기간수익: "
                        f"<span style='color:{dc};font-weight:700'>{format_rate(t.get('dt_prft_rt','0'))}</span></div>",
                        unsafe_allow_html=True)

        with tab_all: draw_list(filtered,"a")
        with tab_up:  draw_list([t for t in filtered if sf(t.get("flu_rt",0))>0],"u")
        with tab_dn:  draw_list([t for t in filtered if sf(t.get("flu_rt",0))<0],"d")

    with col_right:
        if not st.session_state.selected_theme:
            st.markdown(
                f"<div style='text-align:center;padding:80px 20px;color:{C['txt_muted']};font-size:14px'>"
                f"← 왼쪽에서 테마를 선택하면<br>상세 정보와 AI 분석이 표시됩니다.</div>",
                unsafe_allow_html=True)
        else:
            render_detail_panel()

# ═══════════════════════════════════════════════════════════
# 메인
# ═══════════════════════════════════════════════════════════
if not st.session_state.theme_list:
    st.markdown(f"<h1 style='color:{C['txt_pri']}'>📈 테마트래커</h1>", unsafe_allow_html=True)
    st.info("👈 사이드바에서 키움 API 키를 입력하고 **연결 & 데이터 로드**를 눌러주세요.")
    st.stop()

themes  = st.session_state.theme_list
rising  = [t for t in themes if sf(t.get("flu_rt",0))>0]
falling = [t for t in themes if sf(t.get("flu_rt",0))<0]

h1,h2,h3,h4,h5 = st.columns([2.4,0.72,0.72,0.72,0.72])
with h1:
    st.markdown(
        f"<h1 style='margin:0;font-size:24px;font-weight:900;color:{C['txt_pri']}'>📈 테마트래커</h1>"
        f"<div style='font-size:12px;color:{C['txt_muted']};margin-top:2px'>"
        f"전체 {len(themes)}개 · 🔺{len(rising)} · 🔻{len(falling)} · {datetime.now().strftime('%Y-%m-%d %H:%M')}</div>",
        unsafe_allow_html=True)
with h2:
    if st.button("🃏 카드", use_container_width=True,
                 type="primary" if st.session_state.view_mode=="card" else "secondary"):
        st.session_state.update({"view_mode":"card","selected_theme":None,
                                  "ai_analysis":"","selected_stock":None}); st.rerun()
with h3:
    if st.button("📋 리스트", use_container_width=True,
                 type="primary" if st.session_state.view_mode=="list" else "secondary"):
        st.session_state.update({"view_mode":"list","selected_theme":None,
                                  "ai_analysis":"","selected_stock":None}); st.rerun()
with h4:
    if st.button("📊 순위", use_container_width=True,
                 type="primary" if st.session_state.view_mode=="rank" else "secondary"):
        st.session_state.update({"view_mode":"rank","selected_theme":None,
                                  "ai_analysis":"","selected_stock":None}); st.rerun()
with h5:
    if st.button("🔍 종목검색", use_container_width=True,
                 type="primary" if st.session_state.view_mode=="search" else "secondary"):
        st.session_state.update({"view_mode":"search","selected_theme":None,
                                  "ai_analysis":"","selected_stock":None}); st.rerun()

st.markdown(f"<hr style='border-color:{C['divider']};margin:8px 0'>", unsafe_allow_html=True)

if st.session_state.view_mode == "card":
    render_card_view(themes)
elif st.session_state.view_mode == "list":
    render_list_view(themes)
elif st.session_state.view_mode == "rank":
    render_rank_view()
else:
    render_search_view()
