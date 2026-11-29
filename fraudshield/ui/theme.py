
"""Dashboard visual theme: light Vision-UI-style CSS and accent palette."""
from __future__ import annotations

import streamlit as st

ACCENTS = {"red": "#f5365c", "amber": "#fb6340", "green": "#2dce89",
           "blue": "#5e72e4", "violet": "#825ee4"}

CSS = r"""
<style>
:root {
  color-scheme: light;
  --bg:#f5f7fb; --surface:#ffffff; --surface-raised:#ffffff; --line:#e6e9f2;
  --tx:#344767; --dim:#67748e; --mint:#2dce89; --red:#f5365c;
  --amber:#fb6340; --green:#2dce89; --blue:#5e72e4; --violet:#825ee4;
  --grad:linear-gradient(135deg,#7c5cff 0%,#5e72e4 55%,#45c8f1 100%);
}
.stApp { background:var(--bg); color:var(--tx); }
.block-container { max-width:1540px; padding-top:1.55rem; padding-bottom:3rem; }
[data-testid="stHeader"] { background:transparent; }
section[data-testid="stSidebar"] { background:#ffffff; border-right:1px solid var(--line); }
section[data-testid="stSidebar"] > div { padding-top:1.5rem; }
section[data-testid="stSidebar"] h1 { font-size:1.2rem; letter-spacing:-.03em; }
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:var(--dim); }
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { color:var(--dim); }
.brand-strip { display:flex; align-items:center; gap:12px; margin:0 0 1.15rem; }
.brand-mark { display:grid; place-items:center; width:38px; height:38px; border-radius:12px;
  color:#ffffff; background:var(--grad); font-size:19px; font-weight:800;
  box-shadow:0 6px 20px #5e72e445; }
.brand-name { color:#344767; font-size:14px; font-weight:750; letter-spacing:.13em; }
.brand-sub { color:var(--dim); font-size:11px; margin-top:3px; letter-spacing:.04em; }
.sidebar-system-card,.sidebar-queue-card { padding:14px; border:1px solid #e6e9f2; border-radius:14px;
  background:#ffffff; box-shadow:0 6px 18px #5e72e414; }
.sidebar-card-heading { display:flex; align-items:center; gap:8px; color:#a0aec0; font-size:9px;
  font-weight:750; letter-spacing:.12em; }
.sidebar-card-heading strong { margin-left:auto; color:#2dce89; font-size:9px; letter-spacing:.06em; }
.status-pulse { width:7px; height:7px; border-radius:50%; background:#2dce89;
  box-shadow:0 0 0 4px #2dce891f,0 0 12px #2dce8975; }
.sidebar-system-row { display:flex; justify-content:space-between; align-items:center; gap:8px;
  margin-top:13px; color:#67748e; font-size:11px; }
.sidebar-system-row b { color:#344767; font-size:10px; font-weight:600; text-align:right;
  overflow-wrap:anywhere; }
.sidebar-section-label { margin:20px 0 3px; color:#a0aec0; font-size:9px; font-weight:750;
  letter-spacing:.14em; }
.sidebar-queue-card { margin-top:8px; }
.queue-live { padding:3px 7px; border:1px solid #b8f0d8; border-radius:999px;
  color:#1eae6e; background:#e9fbf3; font-size:8px; letter-spacing:.08em; }
.sidebar-queue-stats { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin:15px 0 13px; }
.sidebar-queue-stats > div { min-width:0; }
.sidebar-queue-stats strong { display:block; overflow:hidden; color:#344767; font-size:18px;
  font-weight:720; letter-spacing:-.04em; text-overflow:ellipsis; white-space:nowrap; }
.sidebar-queue-stats span { display:block; margin-top:3px; color:#a0aec0; font-size:9px; }
.sidebar-policy { display:flex; align-items:flex-start; gap:8px; padding-top:11px;
  border-top:1px solid #eef1f7; color:#8392ab; font-size:10px; line-height:1.5; }
.policy-icon { display:grid; flex:0 0 15px; place-items:center; width:15px; height:15px;
  border-radius:50%; color:#5e72e4; background:#eef1fd; font-size:10px; font-weight:700; }
.sidebar-footnote { margin:15px 3px 0; color:#a0aec0; font-size:8px; font-weight:700;
  letter-spacing:.1em; }
.sidebar-footnote span { color:#cbd5e0; padding:0 3px; }
section[data-testid="stSidebar"] [data-testid="stSlider"] { margin-top:2px; }
section[data-testid="stSidebar"] [data-testid="stSlider"] label p {
  color:#344767!important; font-size:12px!important; font-weight:650!important; }
section[data-testid="stSidebar"] [data-testid="stSlider"] [data-testid="stMarkdownContainer"] p {
  color:#8392ab!important; font-size:10px!important; }
section[data-testid="stSidebar"] [data-testid="stSlider"] [role="slider"] {
  box-shadow:0 0 0 4px #5e72e420; }
.system-status { margin-left:auto; padding:7px 11px; border:1px solid #d3ddf9; border-radius:999px;
  color:#5e72e4; background:#eef1fd; font-size:11px; font-weight:650; letter-spacing:.02em; }
.system-status span { color:#2dce89; margin-right:6px; }
.section-label { color:#a0aec0; font-size:10px; font-weight:750; letter-spacing:.14em;
  text-transform:uppercase; margin:1.2rem 0 .45rem; }
.stButtonGroup { width:100%!important; }
[role="radiogroup"][aria-orientation="horizontal"] { display:flex; width:100%; box-sizing:border-box;
  flex-wrap:nowrap; gap:5px; padding:5px; border:1px solid var(--line);
  border-radius:14px; background:#ffffff; }
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"] {
  flex:1 1 0; min-width:0; min-height:38px; white-space:nowrap; border:0!important;
  border-radius:10px!important; color:#67748e!important; background:transparent!important;
  padding-left:4px!important; padding-right:4px!important;
  font-size:11px!important; font-weight:600!important; transition:all .16s ease; }
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"] p {
  margin:0; white-space:nowrap; font-size:11px!important; }
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"]:hover {
  color:#344767!important; background:#f0f2f8!important; }
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"][aria-checked="true"] {
  color:#ffffff!important; background:var(--grad)!important;
  box-shadow:0 4px 12px #5e72e440; }
h1 { font-size:2rem!important; font-weight:720!important; letter-spacing:-.045em!important;
  margin:1.35rem 0 .15rem!important; color:#344767; }
h2,h3 { color:var(--tx); letter-spacing:-.025em; }
[data-testid="stCaptionContainer"] { color:var(--dim); }
.kpi { height:100%; min-height:104px; box-sizing:border-box; background:#ffffff;
  border:1px solid #e6e9f2; border-radius:16px; padding:17px 19px;
  border-top:2px solid var(--ac,#5e72e4); box-shadow:0 6px 18px #5e72e412; }
.kpi .t { color:#a0aec0; font-size:11px; font-weight:700; letter-spacing:.075em; text-transform:uppercase; }
.kpi .v { margin-top:7px; color:var(--ac,#5e72e4); font-size:27px; font-weight:750; letter-spacing:-.04em; }
.kpi .d { margin-top:3px; color:#8392ab; font-size:11px; }
.panel { background:#ffffff; border:1px solid #e6e9f2;
  border-radius:16px; padding:18px 20px; margin-bottom:15px; box-shadow:0 6px 20px #5e72e410; }
.panel h3 { margin:0 0 4px; font-size:15px; font-weight:700; }
.panel .sub { color:#8392ab; font-size:11px; margin-bottom:12px; }
.rag-chunk,.rag-passage { padding:12px 14px; margin:9px 0; border:1px solid #e6e9f2;
  border-radius:12px; background:#ffffff; }
.rag-passage { padding:15px 17px; border-color:#d3ddf9; }
.rag-citation { color:#344767; font-size:12px; font-weight:700; line-height:1.5;
  overflow-wrap:anywhere; }
.rag-citation span { color:#1eae6e; font-weight:600; }
.rag-excerpt { margin-top:6px; color:#67748e; font-size:12px; line-height:1.7;
  overflow-wrap:anywhere; }
.rag-passage .rag-excerpt { color:#4a5878; font-size:13px; line-height:1.75; }
.chip { display:inline-block; padding:4px 10px; border-radius:999px; font-size:11px;
  font-weight:650; letter-spacing:.01em; margin:2px 4px 2px 0; }
.badge-red { background:#f5365c1a; color:var(--red); }
.badge-amber { background:#fb63401a; color:var(--amber); }
.badge-green { background:#2dce891a; color:var(--green); }
.badge-blue { background:#5e72e41a; color:var(--blue); }
.badge-violet { background:#825ee41a; color:var(--violet); }
.mono { font-family:ui-monospace,monospace; font-size:12px; }
.step { display:flex; gap:10px; align-items:flex-start; padding:8px 0;
        border-bottom:1px solid var(--line); }
.step .ico { font-size:18px; width:26px; text-align:center; }
.dim { color:var(--dim); }
[data-testid="stDataFrame"],[data-testid="stTable"] { border:1px solid #e6e9f2; border-radius:12px; overflow:hidden; }
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stTextInput"] [data-baseweb="input"] { background:#ffffff; border-color:#e6e9f2; border-radius:10px; }
/* Modern sidebar selectbox */
section[data-testid="stSidebar"] [data-testid="stSelectbox"] { margin-top:4px; }
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div {
  min-height:42px; border-radius:12px; border:1px solid #e6e9f2;
  box-shadow:0 3px 10px #5e72e40f; transition:border-color .16s ease, box-shadow .16s ease; }
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div:hover {
  border-color:#c7d2f5; }
section[data-testid="stSidebar"] [data-testid="stSelectbox"] label p {
  color:#344767!important; font-size:12px!important; font-weight:650!important; }
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] span {
  color:#344767; font-size:12.5px; font-weight:600; }
/* Sidebar segmented control / radios (data source picker) */
section[data-testid="stSidebar"] div[role="radiogroup"] {
  display:flex!important; flex-direction:column!important; gap:6px!important; width:100%; box-sizing:border-box;
  padding:6px; border:1px solid #e6e9f2; border-radius:14px; background:#f8f9fd; }
section[data-testid="stSidebar"] div[role="radiogroup"] button[data-variant="segmented_control"],
section[data-testid="stSidebar"] div[role="radiogroup"] label {
  display:flex; justify-content:flex-start; align-items:center; width:100%; box-sizing:border-box;
  min-height:40px; padding:0 14px!important; border:0!important;
  border-radius:10px!important; color:#67748e!important; background:transparent!important;
  font-size:12px!important; font-weight:600!important; white-space:nowrap; overflow:visible;
  text-overflow:clip; transition:all .16s ease; }
section[data-testid="stSidebar"] div[role="radiogroup"] button[data-variant="segmented_control"]:hover,
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
  color:#5e72e4!important; background:#eef1fd!important; }
section[data-testid="stSidebar"] div[role="radiogroup"] button[data-variant="segmented_control"][aria-checked="true"] {
  color:#ffffff!important; background:var(--grad)!important;
  box-shadow:0 4px 12px #5e72e440; }
section[data-testid="stSidebar"] div[role="radiogroup"] button[data-variant="segmented_control"][aria-checked="true"] p,
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {
  color:#ffffff!important; white-space:nowrap; }
/* Modern sidebar selectbox */
section[data-testid="stSidebar"] [data-testid="stSelectbox"] { margin-top:4px; }
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div {
  min-height:42px; border-radius:12px!important; border:1px solid #e6e9f2!important;
  background-color:#ffffff!important; color:#344767;
  box-shadow:0 3px 10px #5e72e40f; transition:border-color .16s ease, box-shadow .16s ease; }
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div:hover {
  border-color:#c7d2f5!important; }
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] span {
  color:#344767!important; font-size:12.5px!important; font-weight:600; }
section[data-testid="stSidebar"] [data-testid="stSelectbox"] svg { fill:#67748e!important; }
/* Sidebar file uploader */
section[data-testid="stSidebar"] [data-testid="stFileUploader"] {
  border:1.5px dashed #c7d2f5; border-radius:12px; background:#f8f9fd;
  padding:4px 6px; }
section[data-testid="stSidebar"] [data-testid="stFileUploader"]:hover {
  border-color:#5e72e4; background:#eef1fd; }
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button { border-radius:10px; font-weight:650; }
[data-testid="stButton"] button[kind="primary"] { background:#5e72e4; border-color:#5e72e4; }
hr { border-color:#e6e9f2; }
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
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(5)) {
    grid-template-columns:repeat(2,minmax(0,1fr));
  }
}
/* Shared application polish */
html, body, .stApp, [data-testid="stAppViewContainer"],
.stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp button, .stApp input {
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont,
    "Segoe UI", sans-serif;
  font-feature-settings:"ss01" on;
  text-rendering:optimizeLegibility;
}
.stApp {
  font-size:15px;
  line-height:1.55;
  -webkit-font-smoothing:antialiased;
  -moz-osx-font-smoothing:grayscale;
}
.stApp h1, .stApp h2, .stApp h3 {
  font-family:Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont,
    "Segoe UI", sans-serif;
  font-kerning:normal;
}
.stApp h1 {
  font-size:clamp(1.75rem, 2.2vw, 2.15rem)!important;
  line-height:1.2;
  font-weight:700!important;
  letter-spacing:-.035em!important;
}
.stApp h2 { font-size:1.35rem; line-height:1.3; font-weight:680; }
.stApp h3 { line-height:1.35; }
.stApp p, .stApp label, .stApp [data-testid="stMarkdownContainer"] {
  line-height:1.55;
}
.block-container { padding-top:1.2rem; }
.page-eyebrow {
  margin:1.35rem 0 -.9rem; color:#a0aec0; font-size:10px; font-weight:750;
  letter-spacing:.13em; text-transform:uppercase;
}
h1 { margin-top:1.1rem!important; }
.brand-mark { transition:transform .18s ease, box-shadow .18s ease; }
.brand-mark:hover { transform:translateY(-1px); box-shadow:0 9px 26px #5e72e455; }
.kpi { transition:transform .18s ease, border-color .18s ease, box-shadow .18s ease; }
.kpi:hover { transform:translateY(-2px); border-color:#c7d2f5; box-shadow:0 12px 28px #5e72e425; }
.panel { transition:border-color .18s ease, box-shadow .18s ease; }
.panel:hover { border-color:#d3ddf9; box-shadow:0 12px 30px #5e72e41e; }
[data-testid="stButton"] button, [data-testid="stDownloadButton"] button {
  min-height:40px; transition:transform .16s ease, border-color .16s ease, background .16s ease;
}
[data-testid="stButton"] button:hover, [data-testid="stDownloadButton"] button:hover {
  transform:translateY(-1px); border-color:#b8c6f0;
}
[data-testid="stButton"] button:focus-visible,
[data-testid="stDownloadButton"] button:focus-visible,
[data-baseweb="select"]:focus-within, [data-baseweb="input"]:focus-within {
  outline:2px solid #5e72e4!important; outline-offset:2px;
}
[data-testid="stDataFrame"], [data-testid="stTable"] { box-shadow:0 5px 16px #5e72e410; }
[data-testid="stDataFrame"] thead tr th { color:#4a5878; font-weight:700; }
[data-testid="stCaptionContainer"] p { font-size:13px; line-height:1.55; }
@media (max-width:700px) {
  .block-container { padding: .8rem .85rem 2rem; }
  .page-eyebrow { margin-top:1rem; }
  [role="radiogroup"][aria-orientation="horizontal"] { flex-wrap:wrap; }
  [role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"] {
    flex:1 1 27%; min-height:40px;
  }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { scroll-behavior:auto!important; transition:none!important; }
}
</style>
"""


def inject_theme() -> None:
    """Apply the shared FraudShield light theme."""
    st.markdown(CSS, unsafe_allow_html=True)
