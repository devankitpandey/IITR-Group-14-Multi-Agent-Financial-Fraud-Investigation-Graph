
"""Dashboard visual theme: light FinTech workspace with a midnight sidebar.

Central CSS + accent palette shared by all 10 screens. Colours:
  background  #F4F7FB (light slate)      panels  #FFFFFF (white)
  sidebar     #101B2D (midnight navy)
  actions     #3B82F6 (electric blue)   AI/graph #22D3EE (cyan)
  critical    #EF4444 (red)             medium  #F59E0B (amber)
  success     #10B981 (green)
"""
from __future__ import annotations

import streamlit as st

ACCENTS = {"red": "#EF4444", "amber": "#F59E0B", "green": "#10B981",
           "blue": "#3B82F6", "violet": "#22D3EE"}  # violet slot = cyan (AI / graph)

CSS = r"""
<style>
:root {
  color-scheme: dark;
  --bg:#101B2D; --surface:#1B2A41; --surface-raised:#22334E; --line:#2A3B55;
  --tx:#E2E8F0; --dim:#94A3B8; --faint:#64748B;
  --mint:#10B981; --red:#EF4444; --amber:#F59E0B; --green:#10B981;
  --blue:#3B82F6; --cyan:#22D3EE;
  --grad:linear-gradient(135deg,#3B82F6 0%,#22D3EE 100%);
}
.stApp { background:var(--bg); color:var(--tx); }
.block-container { max-width:1540px; padding-top:1.2rem; padding-bottom:3rem; }
[data-testid="stHeader"] { background:transparent; }
[data-testid="stAppViewContainer"] { background:
  radial-gradient(1200px 500px at 85% -10%, #22D3EE08 0%, transparent 60%),
  radial-gradient(900px 420px at -10% 0%, #3B82F60C 0%, transparent 55%), var(--bg); }

/* ── Sidebar ─────────────────────────────────────────────────────────── */
section[data-testid="stSidebar"] { background:#16233A; border-right:1px solid var(--line); }
section[data-testid="stSidebar"] > div { padding-top:1.5rem; }
section[data-testid="stSidebar"] h1 { font-size:1.2rem; letter-spacing:-.03em; }
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:var(--dim); }
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { color:var(--dim); }
.brand-strip { display:flex; align-items:center; gap:12px; margin:0 0 1.15rem; }
.brand-mark { display:grid; place-items:center; width:38px; height:38px; border-radius:12px;
  color:#0B1220; background:var(--grad); font-size:19px; font-weight:800;
  box-shadow:0 6px 20px #3B82F640; transition:transform .18s ease, box-shadow .18s ease; }
.brand-mark:hover { transform:translateY(-1px); box-shadow:0 9px 26px #22D3EE50; }
.brand-name { color:var(--tx); font-size:14px; font-weight:750; letter-spacing:.13em; }
.brand-sub { color:var(--faint); font-size:11px; margin-top:3px; letter-spacing:.04em; }
.sidebar-system-card,.sidebar-queue-card { padding:14px; border:1px solid var(--line);
  border-radius:14px; background:var(--surface); box-shadow:0 6px 18px #00000035; }
.sidebar-card-heading { display:flex; align-items:center; gap:8px; color:var(--faint);
  font-size:9px; font-weight:750; letter-spacing:.12em; }
.sidebar-card-heading strong { margin-left:auto; color:var(--green); font-size:9px; letter-spacing:.06em; }
.status-pulse { width:7px; height:7px; border-radius:50%; background:var(--green);
  box-shadow:0 0 0 4px #10B98122,0 0 12px #10B98180; }
.sidebar-system-row { display:flex; justify-content:space-between; align-items:center; gap:8px;
  margin-top:13px; color:var(--dim); font-size:11px; }
.sidebar-system-row b { color:var(--tx); font-size:10px; font-weight:600; text-align:right;
  overflow-wrap:anywhere; }
.sidebar-section-label { margin:20px 0 3px; color:var(--faint); font-size:9px; font-weight:750;
  letter-spacing:.14em; }
.sidebar-queue-card { margin-top:8px; }
.queue-live { padding:3px 7px; border:1px solid #10B98155; border-radius:999px;
  color:var(--green); background:#10B98118; font-size:8px; letter-spacing:.08em; }
.sidebar-queue-stats { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin:15px 0 13px; }
.sidebar-queue-stats > div { min-width:0; }
.sidebar-queue-stats strong { display:block; overflow:hidden; color:var(--tx); font-size:18px;
  font-weight:720; letter-spacing:-.04em; text-overflow:ellipsis; white-space:nowrap; }
.sidebar-queue-stats span { display:block; margin-top:3px; color:var(--faint); font-size:9px; }
.sidebar-policy { display:flex; align-items:flex-start; gap:8px; padding-top:11px;
  border-top:1px solid var(--line); color:var(--dim); font-size:10px; line-height:1.5; }
.policy-icon { display:grid; flex:0 0 15px; place-items:center; width:15px; height:15px;
  border-radius:50%; color:var(--blue); background:#3B82F61F; font-size:10px; font-weight:700; }
.sidebar-footnote { margin:15px 3px 0; color:var(--faint); font-size:8px; font-weight:700;
  letter-spacing:.1em; }
.sidebar-footnote span { color:var(--line); padding:0 3px; }
section[data-testid="stSidebar"] [data-testid="stSlider"] { margin-top:2px; }
section[data-testid="stSidebar"] [data-testid="stSlider"] label p {
  color:var(--tx)!important; font-size:12px!important; font-weight:650!important; }
section[data-testid="stSidebar"] [data-testid="stSlider"] [data-testid="stMarkdownContainer"] p {
  color:var(--dim)!important; font-size:10px!important; }
section[data-testid="stSidebar"] [data-testid="stSlider"] [role="slider"] {
  background:var(--blue); box-shadow:0 0 0 4px #3B82F630; }
.system-status { margin-left:auto; padding:7px 11px; border:1px solid #3B82F655;
  border-radius:999px; color:var(--cyan); background:#22D3EE10; font-size:11px;
  font-weight:650; letter-spacing:.02em; }
.system-status span { color:var(--green); margin-right:6px; }

/* ── Navigation (segmented controls) ─────────────────────────────────── */
.section-label { color:var(--faint); font-size:10px; font-weight:750; letter-spacing:.14em;
  text-transform:uppercase; margin:1.2rem 0 .45rem; }
.stButtonGroup { width:100%!important; }
[role="radiogroup"][aria-orientation="horizontal"] { display:flex; width:100%; box-sizing:border-box;
  flex-wrap:nowrap; gap:5px; padding:5px; border:1px solid var(--line);
  border-radius:14px; background:var(--surface); }
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"] {
  flex:1 1 0; min-width:0; min-height:38px; white-space:nowrap; border:0!important;
  border-radius:10px!important; color:var(--dim)!important; background:transparent!important;
  padding-left:4px!important; padding-right:4px!important;
  font-size:11px!important; font-weight:600!important; transition:all .16s ease; }
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"] p {
  margin:0; white-space:nowrap; font-size:11px!important; }
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"]:hover {
  color:var(--tx)!important; background:var(--surface-raised)!important; }
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"][aria-checked="true"] {
  color:#0B1220!important; background:var(--grad)!important;
  box-shadow:0 4px 12px #3B82F640; }
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"][aria-checked="true"] p {
  color:#0B1220!important; }

/* ── Typography ──────────────────────────────────────────────────────── */
html, body, .stApp, [data-testid="stAppViewContainer"],
.stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp button, .stApp input {
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont,
    "Segoe UI", sans-serif;
  font-feature-settings:"ss01" on;
  text-rendering:optimizeLegibility;
}
.stApp { font-size:15px; line-height:1.55;
  -webkit-font-smoothing:antialiased; -moz-osx-font-smoothing:grayscale; }
.stApp h1, .stApp h2, .stApp h3 {
  font-family:Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont,
    "Segoe UI", sans-serif; font-kerning:normal; }
h1 { font-size:clamp(1.75rem, 2.2vw, 2.15rem)!important; line-height:1.2;
  font-weight:700!important; letter-spacing:-.035em!important;
  margin:1.1rem 0 .15rem!important; color:var(--tx); }
h2 { font-size:1.35rem; line-height:1.3; font-weight:680; }
h2,h3 { color:var(--tx); letter-spacing:-.025em; }
h3 { line-height:1.35; }
.stApp p, .stApp label, .stApp [data-testid="stMarkdownContainer"] { line-height:1.55; }
[data-testid="stCaptionContainer"] { color:var(--dim); }
[data-testid="stCaptionContainer"] p { font-size:13px; line-height:1.55; }
.page-eyebrow { margin:1.35rem 0 -.9rem; color:var(--faint); font-size:10px;
  font-weight:750; letter-spacing:.13em; text-transform:uppercase; }

/* ── KPI cards & panels ──────────────────────────────────────────────── */
.kpi { height:100%; min-height:104px; box-sizing:border-box; background:var(--surface);
  border:1px solid var(--line); border-radius:16px; padding:17px 19px;
  border-top:2px solid var(--ac,#3B82F6); box-shadow:0 6px 18px #00000030;
  transition:transform .18s ease, border-color .18s ease, box-shadow .18s ease; }
.kpi:hover { transform:translateY(-2px); border-color:var(--ac,#3B82F6);
  box-shadow:0 12px 28px #00000045; }
.kpi .t { color:var(--faint); font-size:11px; font-weight:700; letter-spacing:.075em;
  text-transform:uppercase; }
.kpi .v { margin-top:7px; color:var(--ac,#3B82F6); font-size:27px; font-weight:750;
  letter-spacing:-.04em; }
.kpi .d { margin-top:3px; color:var(--dim); font-size:11px; }
.panel { background:var(--surface); border:1px solid var(--line);
  border-radius:16px; padding:18px 20px; margin-bottom:15px; box-shadow:0 6px 20px #00000028;
  transition:border-color .18s ease, box-shadow .18s ease; }
.panel:hover { border-color:#3B82F650; box-shadow:0 12px 30px #00000038; }
.panel h3 { margin:0 0 4px; font-size:15px; font-weight:700; }
.panel .sub { color:var(--dim); font-size:11px; margin-bottom:12px; }

/* ── RAG passages, chips, steps ──────────────────────────────────────── */
.rag-chunk,.rag-passage { padding:12px 14px; margin:9px 0; border:1px solid var(--line);
  border-radius:12px; background:var(--surface); }
.rag-passage { padding:15px 17px; border-color:#22D3EE40; }
.rag-citation { color:var(--tx); font-size:12px; font-weight:700; line-height:1.5;
  overflow-wrap:anywhere; }
.rag-citation span { color:var(--green); font-weight:600; }
.rag-excerpt { margin-top:6px; color:var(--dim); font-size:12px; line-height:1.7;
  overflow-wrap:anywhere; }
.rag-passage .rag-excerpt { color:#C3CFDF; font-size:13px; line-height:1.75; }
.chip { display:inline-block; padding:4px 10px; border-radius:999px; font-size:11px;
  font-weight:650; letter-spacing:.01em; margin:2px 4px 2px 0; }
.badge-red { background:#EF444422; color:#F87171; border:1px solid #EF444440; }
.badge-amber { background:#F59E0B22; color:#FBBF24; border:1px solid #F59E0B40; }
.badge-green { background:#10B98122; color:#34D399; border:1px solid #10B98140; }
.badge-blue { background:#3B82F622; color:#60A5FA; border:1px solid #3B82F640; }
.badge-violet { background:#22D3EE22; color:#67E8F9; border:1px solid #22D3EE40; }
.mono { font-family:ui-monospace,monospace; font-size:12px; }
.step { display:flex; gap:10px; align-items:flex-start; padding:8px 0;
  border-bottom:1px solid var(--line); }
.step .ico { font-size:18px; width:26px; text-align:center; }
.dim { color:var(--dim); }

/* ── Tables & inputs ─────────────────────────────────────────────────── */
[data-testid="stDataFrame"],[data-testid="stTable"] { border:1px solid var(--line);
  border-radius:12px; overflow:hidden; box-shadow:0 5px 16px #00000025; }
[data-testid="stDataFrame"] thead tr th { color:#C3CFDF; font-weight:700; }
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stTextInput"] [data-baseweb="input"] { background:var(--surface);
  border-color:var(--line); border-radius:10px; }
section[data-testid="stSidebar"] [data-testid="stSelectbox"] { margin-top:4px; }
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div {
  min-height:42px; border-radius:12px!important; border:1px solid var(--line)!important;
  background-color:var(--surface)!important; color:var(--tx);
  box-shadow:0 3px 10px #00000025; transition:border-color .16s ease, box-shadow .16s ease; }
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div:hover {
  border-color:#3B82F680!important; }
section[data-testid="stSidebar"] [data-testid="stSelectbox"] label p {
  color:var(--tx)!important; font-size:12px!important; font-weight:650!important; }
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] span {
  color:var(--tx)!important; font-size:12.5px!important; font-weight:600; }
section[data-testid="stSidebar"] [data-testid="stSelectbox"] svg { fill:var(--dim)!important; }

/* Sidebar segmented control / radios (data source picker) */
section[data-testid="stSidebar"] div[role="radiogroup"] {
  display:flex!important; flex-direction:column!important; gap:6px!important; width:100%;
  box-sizing:border-box; padding:6px; border:1px solid var(--line); border-radius:14px;
  background:var(--surface); }
section[data-testid="stSidebar"] div[role="radiogroup"] button[data-variant="segmented_control"],
section[data-testid="stSidebar"] div[role="radiogroup"] label {
  display:flex; justify-content:flex-start; align-items:center; width:100%; box-sizing:border-box;
  min-height:40px; padding:0 14px!important; border:0!important;
  border-radius:10px!important; color:var(--dim)!important; background:transparent!important;
  font-size:12px!important; font-weight:600!important; white-space:nowrap; overflow:visible;
  text-overflow:clip; transition:all .16s ease; }
section[data-testid="stSidebar"] div[role="radiogroup"] button[data-variant="segmented_control"]:hover,
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
  color:var(--cyan)!important; background:var(--surface-raised)!important; }
section[data-testid="stSidebar"] div[role="radiogroup"] button[data-variant="segmented_control"][aria-checked="true"] {
  color:#0B1220!important; background:var(--grad)!important;
  box-shadow:0 4px 12px #3B82F640; }
section[data-testid="stSidebar"] div[role="radiogroup"] button[data-variant="segmented_control"][aria-checked="true"] p,
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {
  color:#0B1220!important; white-space:nowrap; }

/* Sidebar file uploader */
section[data-testid="stSidebar"] [data-testid="stFileUploader"] {
  border:1.5px dashed #3B82F655; border-radius:12px; background:var(--surface);
  padding:4px 6px; }
section[data-testid="stSidebar"] [data-testid="stFileUploader"]:hover {
  border-color:var(--cyan); background:var(--surface-raised); }

/* ── Buttons ─────────────────────────────────────────────────────────── */
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button {
  border-radius:10px; font-weight:650; min-height:40px;
  transition:transform .16s ease, border-color .16s ease, background .16s ease; }
[data-testid="stButton"] button[kind="primary"] { background:var(--blue);
  border-color:var(--blue); color:#ffffff; }
[data-testid="stButton"] button[kind="primary"]:hover { background:#2F6FDB;
  border-color:#2F6FDB; }
[data-testid="stButton"] button:hover, [data-testid="stDownloadButton"] button:hover {
  transform:translateY(-1px); border-color:var(--blue); }
[data-testid="stButton"] button:focus-visible,
[data-testid="stDownloadButton"] button:focus-visible,
[data-baseweb="select"]:focus-within, [data-baseweb="input"]:focus-within {
  outline:2px solid var(--cyan)!important; outline-offset:2px; }
hr { border-color:var(--line); }

/* ── Responsive & motion ─────────────────────────────────────────────── */
@media (max-width:900px) {
  .block-container { padding:1rem 1rem 2rem; }
  .brand-strip { flex-wrap:wrap; }
  .system-status { margin-left:0; }
}
@media (max-width:1100px) {
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(5)) {
    display:grid!important; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.8rem;
  }
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(5)) > [data-testid="stColumn"] {
    width:auto!important; min-width:0!important; flex:initial!important;
  }
}
@media (max-width:700px) {
  .block-container { padding: .8rem .85rem 2rem; }
  .page-eyebrow { margin-top:1rem; }
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(5)) {
    grid-template-columns:repeat(2,minmax(0,1fr));
  }
  [role="radiogroup"][aria-orientation="horizontal"] { flex-wrap:wrap; }
  [role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"] {
    flex:1 1 27%; min-height:40px;
  }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { scroll-behavior:auto!important; transition:none!important; }
}

/* Light workspace with a persistent midnight sidebar. */
.brand-strip { min-height:48px; margin:.85rem 0 1.15rem; padding-top:4px; }
.brand-mark { flex:0 0 38px; line-height:1; }
.brand-name span { color:#64748B!important; }
:root {
  color-scheme:light;
  --bg:#F4F7FB; --surface:#FFFFFF; --surface-raised:#F1F5F9; --line:#E2E8F0;
  --tx:#172033; --dim:#64748B; --faint:#64748B;
}
.stApp { background:var(--bg); color:var(--tx); }
[data-testid="stAppViewContainer"] { background:
  radial-gradient(1000px 420px at 90% -10%, #3B82F60A 0%, transparent 60%), var(--bg); }
[data-testid="stHeader"] { background:#F4F7FB; }
.kpi,.panel,.rag-chunk,.rag-passage {
  background:#FFFFFF; border-color:#E2E8F0; box-shadow:0 4px 16px #1720330A;
}
.kpi { border-top-width:1px; }
.kpi .t { color:#64748B; }
.kpi .v { color:#172033; }
.kpi .d,.panel .sub { color:#64748B; }
.panel:hover,.kpi:hover { box-shadow:0 8px 24px #17203312; }
[role="radiogroup"][aria-orientation="horizontal"] { background:#FFFFFF; }
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"][aria-checked="true"],
section[data-testid="stSidebar"] div[role="radiogroup"] button[data-variant="segmented_control"][aria-checked="true"] {
  color:#FFFFFF!important; background:#3B82F6!important;
}
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"][aria-checked="true"] p {
  color:#FFFFFF!important;
}
.rag-passage .rag-excerpt,[data-testid="stDataFrame"] thead tr th { color:#475569; }
.badge-red { background:#FEE2E2; color:#B91C1C; border-color:#FECACA; }
.badge-amber { background:#FEF3C7; color:#92400E; border-color:#FDE68A; }
.badge-green { background:#D1FAE5; color:#047857; border-color:#A7F3D0; }
.badge-blue { background:#DBEAFE; color:#1D4ED8; border-color:#BFDBFE; }
.badge-violet { background:#CFFAFE; color:#0E7490; border-color:#A5F3FC; }
[data-testid="stDataFrame"],[data-testid="stTable"] { box-shadow:0 3px 12px #17203308; }
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stTextInput"] [data-baseweb="input"] { background:#FFFFFF; }
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button {
  background:#FFFFFF; color:#334155; border-color:#D8E0EB;
}
[data-testid="stButton"] button[kind="primary"] { background:#3B82F6; color:#FFFFFF; border-color:#3B82F6; }
.system-status { color:#0E7490; background:#ECFEFF; border-color:#A5F3FC; }
section[data-testid="stSidebar"] {
  --surface:#16233A; --surface-raised:#22334E; --line:#2A3B55;
  --tx:#E2E8F0; --dim:#94A3B8; --faint:#64748B;
  background:#101B2D; border-right:1px solid #2A3B55;
}
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div {
  background-color:#16233A!important;
}
section[data-testid="stSidebar"] [data-testid="stFileUploader"] { background:#16233A; }
section[data-testid="stSidebar"] div[role="radiogroup"] { background:#16233A; }
</style>
"""


def inject_theme() -> None:
    """Apply the light FinTech workspace and dark navigation sidebar."""
    st.markdown(CSS, unsafe_allow_html=True)
    try:
        import plotly.io as pio
        import plotly.graph_objects as go
        light = go.layout.Template(pio.templates["plotly_white"])
        light.layout.update(
            paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
            font=dict(family="Inter, sans-serif", color="#475569"),
            colorway=["#3B82F6", "#0891B2", "#EF4444", "#F59E0B", "#10B981",
                      "#60A5FA", "#22D3EE", "#F87171"],
            xaxis=dict(gridcolor="#E2E8F0", zerolinecolor="#CBD5E1"),
            yaxis=dict(gridcolor="#E2E8F0", zerolinecolor="#CBD5E1"),
        )
        pio.templates["fraudshield_light"] = light
        pio.templates.default = "fraudshield_light"
    except ImportError:
        pass  # plotly is an optional UI extra; charts fall back to their own defaults
