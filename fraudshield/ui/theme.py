
"""Dashboard visual theme: dark investigation-console CSS and accent palette."""
from __future__ import annotations

import streamlit as st

ACCENTS = {"red": "#ff4d6d", "amber": "#ffb020", "green": "#06d6a0",
           "blue": "#4d9fff", "violet": "#9b6bff"}

CSS = r"""
<style>
:root {
  color-scheme: dark;
  --bg:#0a101d; --surface:#111b2b; --surface-raised:#152238; --line:#24334a;
  --tx:#edf3fb; --dim:#91a1b8; --mint:#68e0c0; --red:#ff6b7d;
  --amber:#f5bd68; --green:#68d6a7; --blue:#78b8ff; --violet:#b8a0ff;
}
.stApp { background:radial-gradient(ellipse at 75% -15%, #1b3150 0, transparent 38%),var(--bg); color:var(--tx); }
.block-container { max-width:1540px; padding-top:1.55rem; padding-bottom:3rem; }
[data-testid="stHeader"] { background:transparent; }
section[data-testid="stSidebar"] { background:linear-gradient(180deg,#0d1726 0%,#0a111d 100%); border-right:1px solid var(--line); }
section[data-testid="stSidebar"] > div { padding-top:1.5rem; }
section[data-testid="stSidebar"] h1 { font-size:1.2rem; letter-spacing:-.03em; }
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:var(--dim); }
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { color:var(--dim); }
.brand-strip { display:flex; align-items:center; gap:12px; margin:0 0 1.15rem; }
.brand-mark { display:grid; place-items:center; width:38px; height:38px; border-radius:12px;
  color:#071520; background:linear-gradient(145deg,#8af0d2,#4bbda9); font-size:19px; font-weight:800;
  box-shadow:0 6px 24px #48c9b42b; }
.brand-name { color:#f0f5fc; font-size:14px; font-weight:750; letter-spacing:.13em; }
.brand-sub { color:var(--dim); font-size:11px; margin-top:3px; letter-spacing:.04em; }
.sidebar-system-card,.sidebar-queue-card { padding:14px; border:1px solid #263950; border-radius:14px;
  background:linear-gradient(145deg,#121f31,#0f1928); box-shadow:0 8px 22px #02081224; }
.sidebar-card-heading { display:flex; align-items:center; gap:8px; color:#7f93ad; font-size:9px;
  font-weight:750; letter-spacing:.12em; }
.sidebar-card-heading strong { margin-left:auto; color:#8ee1c2; font-size:9px; letter-spacing:.06em; }
.status-pulse { width:7px; height:7px; border-radius:50%; background:#63d8a6;
  box-shadow:0 0 0 4px #63d8a61b,0 0 12px #63d8a675; }
.sidebar-system-row { display:flex; justify-content:space-between; align-items:center; gap:8px;
  margin-top:13px; color:#8395ac; font-size:11px; }
.sidebar-system-row b { color:#d5dfec; font-size:10px; font-weight:600; text-align:right;
  overflow-wrap:anywhere; }
.sidebar-section-label { margin:20px 0 3px; color:#8095af; font-size:9px; font-weight:750;
  letter-spacing:.14em; }
.sidebar-queue-card { margin-top:8px; }
.queue-live { padding:3px 7px; border:1px solid #2b594b; border-radius:999px;
  color:#8ee1c2; background:#123126; font-size:8px; letter-spacing:.08em; }
.sidebar-queue-stats { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin:15px 0 13px; }
.sidebar-queue-stats > div { min-width:0; }
.sidebar-queue-stats strong { display:block; overflow:hidden; color:#edf4fc; font-size:18px;
  font-weight:720; letter-spacing:-.04em; text-overflow:ellipsis; white-space:nowrap; }
.sidebar-queue-stats span { display:block; margin-top:3px; color:#8193aa; font-size:9px; }
.sidebar-policy { display:flex; align-items:flex-start; gap:8px; padding-top:11px;
  border-top:1px solid #26364a; color:#98a9be; font-size:10px; line-height:1.5; }
.policy-icon { display:grid; flex:0 0 15px; place-items:center; width:15px; height:15px;
  border-radius:50%; color:#91c9ff; background:#24405a; font-size:10px; font-weight:700; }
.sidebar-footnote { margin:15px 3px 0; color:#667991; font-size:8px; font-weight:700;
  letter-spacing:.1em; }
.sidebar-footnote span { color:#3e526a; padding:0 3px; }
section[data-testid="stSidebar"] [data-testid="stSlider"] { margin-top:2px; }
section[data-testid="stSidebar"] [data-testid="stSlider"] label p {
  color:#dce7f3!important; font-size:12px!important; font-weight:650!important; }
section[data-testid="stSidebar"] [data-testid="stSlider"] [data-testid="stMarkdownContainer"] p {
  color:#9cb0c7!important; font-size:10px!important; }
section[data-testid="stSidebar"] [data-testid="stSlider"] [role="slider"] {
  box-shadow:0 0 0 4px #ff6b7d20; }
.system-status { margin-left:auto; padding:7px 11px; border:1px solid #27443f; border-radius:999px;
  color:#a5e8d2; background:#10251f; font-size:11px; font-weight:650; letter-spacing:.02em; }
.system-status span { color:var(--mint); margin-right:6px; }
.section-label { color:#70839c; font-size:10px; font-weight:750; letter-spacing:.14em;
  text-transform:uppercase; margin:1.2rem 0 .45rem; }
.stButtonGroup { width:100%!important; }
[role="radiogroup"][aria-orientation="horizontal"] { display:flex; width:100%; box-sizing:border-box;
  flex-wrap:nowrap; gap:5px; padding:5px; border:1px solid var(--line);
  border-radius:14px; background:#101a29; }
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"] {
  flex:1 1 0; min-width:0; min-height:38px; white-space:nowrap; border:0!important;
  border-radius:10px!important; color:#9eafc5!important; background:transparent!important;
  padding-left:4px!important; padding-right:4px!important;
  font-size:11px!important; font-weight:600!important; transition:all .16s ease; }
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"] p {
  margin:0; white-space:nowrap; font-size:11px!important; }
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"]:hover {
  color:#e7f2ff!important; background:#1a2a3e!important; }
[role="radiogroup"][aria-orientation="horizontal"] button[data-variant="segmented_control"][aria-checked="true"] {
  color:#eafff8!important; background:linear-gradient(135deg,#1d514d,#193e4b)!important;
  box-shadow:inset 0 0 0 1px #36766c; }
h1 { font-size:2rem!important; font-weight:720!important; letter-spacing:-.045em!important;
  margin:1.35rem 0 .15rem!important; }
h2,h3 { color:var(--tx); letter-spacing:-.025em; }
[data-testid="stCaptionContainer"] { color:var(--dim); }
.kpi { height:100%; min-height:104px; box-sizing:border-box; background:linear-gradient(145deg,#152237,#111b2b);
  border:1px solid #26364d; border-radius:16px; padding:17px 19px;
  border-top:2px solid var(--ac,#78b8ff); box-shadow:0 8px 24px #02081230; }
.kpi .t { color:#9aabc1; font-size:11px; font-weight:700; letter-spacing:.075em; text-transform:uppercase; }
.kpi .v { margin-top:7px; color:var(--ac,#78b8ff); font-size:27px; font-weight:750; letter-spacing:-.04em; }
.kpi .d { margin-top:3px; color:#8496ad; font-size:11px; }
.panel { background:linear-gradient(145deg,#131f31,#101a29); border:1px solid #26364b;
  border-radius:16px; padding:18px 20px; margin-bottom:15px; box-shadow:0 9px 28px #02081225; }
.panel h3 { margin:0 0 4px; font-size:15px; font-weight:700; }
.panel .sub { color:#899bb2; font-size:11px; margin-bottom:12px; }
.rag-chunk,.rag-passage { padding:12px 14px; margin:9px 0; border:1px solid #26364b;
  border-radius:12px; background:linear-gradient(145deg,#142137,#101a29); }
.rag-passage { padding:15px 17px; border-color:#2b4658; }
.rag-citation { color:#d5e2ef; font-size:12px; font-weight:700; line-height:1.5;
  overflow-wrap:anywhere; }
.rag-citation span { color:var(--mint); font-weight:600; }
.rag-excerpt { margin-top:6px; color:#a5b4c8; font-size:12px; line-height:1.7;
  overflow-wrap:anywhere; }
.rag-passage .rag-excerpt { color:#c0ccda; font-size:13px; line-height:1.75; }
.chip { display:inline-block; padding:4px 10px; border-radius:999px; font-size:11px;
  font-weight:650; letter-spacing:.01em; margin:2px 4px 2px 0; }
.badge-red { background:#ff6b7d1c; color:var(--red); }
.badge-amber { background:#f5bd681c; color:var(--amber); }
.badge-green { background:#68d6a71c; color:var(--green); }
.badge-blue { background:#78b8ff1c; color:var(--blue); }
.badge-violet { background:#b8a0ff1c; color:var(--violet); }
.mono { font-family:ui-monospace,monospace; font-size:12px; }
.step { display:flex; gap:10px; align-items:flex-start; padding:8px 0;
        border-bottom:1px solid var(--line); }
.step .ico { font-size:18px; width:26px; text-align:center; }
.dim { color:var(--dim); }
[data-testid="stDataFrame"],[data-testid="stTable"] { border:1px solid #26364b; border-radius:12px; overflow:hidden; }
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stTextInput"] [data-baseweb="input"] { background:#101b2b; border-color:#2a3b52; border-radius:10px; }
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button { border-radius:10px; font-weight:650; }
[data-testid="stButton"] button[kind="primary"] { background:#167b70; border-color:#269688; }
hr { border-color:#26364b; }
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
  margin:1.35rem 0 -.9rem; color:#7f93ad; font-size:10px; font-weight:750;
  letter-spacing:.13em; text-transform:uppercase;
}
h1 { margin-top:1.1rem!important; }
.brand-mark { transition:transform .18s ease, box-shadow .18s ease; }
.brand-mark:hover { transform:translateY(-1px); box-shadow:0 9px 28px #48c9b43b; }
.kpi { transition:transform .18s ease, border-color .18s ease, box-shadow .18s ease; }
.kpi:hover { transform:translateY(-2px); border-color:#3a526f; box-shadow:0 12px 30px #02081245; }
.panel { transition:border-color .18s ease, box-shadow .18s ease; }
.panel:hover { border-color:#30445e; box-shadow:0 12px 32px #02081235; }
[data-testid="stButton"] button, [data-testid="stDownloadButton"] button {
  min-height:40px; transition:transform .16s ease, border-color .16s ease, background .16s ease;
}
[data-testid="stButton"] button:hover, [data-testid="stDownloadButton"] button:hover {
  transform:translateY(-1px); border-color:#4b6a89;
}
[data-testid="stButton"] button:focus-visible,
[data-testid="stDownloadButton"] button:focus-visible,
[data-baseweb="select"]:focus-within, [data-baseweb="input"]:focus-within {
  outline:2px solid #68e0c0!important; outline-offset:2px;
}
[data-testid="stDataFrame"], [data-testid="stTable"] { box-shadow:0 5px 16px #02081220; }
[data-testid="stDataFrame"] thead tr th { color:#b9c8da; font-weight:700; }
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
    """Apply the shared FraudShield dark theme."""
    st.markdown(CSS, unsafe_allow_html=True)
