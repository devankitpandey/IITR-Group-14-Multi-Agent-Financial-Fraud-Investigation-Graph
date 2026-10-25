# FraudShield AI — Design System

> Visual direction, colours, typography and page layouts for the Streamlit investigator app.

## 1. Direction

**Calm forensic console** — dense, quiet, colour only for risk/evidence/AI. Works within Streamlit's theming + light custom CSS.

## 2. Theme

```toml
# .streamlit/config.toml
[theme]
base = "dark"
primaryColor = "#3B82F6"
backgroundColor = "#0E1117"
secondaryBackgroundColor = "#161B22"
textColor = "#E6EDF3"
font = "sans serif"

[server]
headless = true
```

Light-mode option for auditors/print: switch `base = "light"` via a separate config or Streamlit's settings menu.

## 3. Semantic Colours

| Token | Hex (dark) | Use |
|---|---|---|
| risk-high | `#F85149` | High priority |
| risk-med | `#D29922` | Medium |
| risk-low | `#3FB950` | Low / cleared |
| evidence | `#A371F7` | Evidence chips |
| ai | `#22D3EE` | AI-generated blocks |
| uncertain | `#768390` | Uncertainty / alternatives |
| muted | `#8B949E` | Meta text |

Always pair colour with text/icon (`🔴 HIGH`, `🟠 MED`, `🟢 LOW`).

## 4. Typography

- UI: **Inter** · IDs/amounts: **JetBrains Mono** (tabular numbers) · PDF: **Source Serif 4**
- Amounts in Indian format option: `₹12,34,567`

```python
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=JetBrains+Mono:wght@500&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
code, .mono { font-family: 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; }
.ai-block { border-left: 3px solid #22D3EE; padding: .5rem 1rem; }
.uncertain { border: 1px dashed #768390; padding: .5rem 1rem; }
.chip { background:#2A1F3D; color:#A371F7; padding:2px 6px; border-radius:6px; font-family:'JetBrains Mono'; }
</style>""", unsafe_allow_html=True)
```

## 5. Pages

| Page | Content |
|---|---|
| **Home** | My queue count, SLA breaches, KPIs (`st.metric`) |
| **1 Alerts** | AgGrid table (priority, score, reasons, SLA), filters in sidebar, bulk assign |
| **2 Case** | Tabs: Overview · Network · Timeline · Evidence · Trace · Report |
| **3 Rules** | YAML editor, backtest results, submit for approval |
| **4 Models** | Versions, metrics, drift (Plotly) |
| **5 Analytics** | FP rate, MTTI, alert volume, LLM cost |
| **6 Audit** | Searchable log, export CSV |

## 6. Case Page Layout

```
[FRD-00123]  🔴 HIGH · Pass-through chain · SLA 3h12m        [Assign ▾]
┌ Tabs: Overview | Network | Timeline | Evidence | Trace | Report ┐
│ Overview:                                                       │
│  col1: st.metric(score) · reason codes · SHAP bar               │
│  col2: AI summary (ai-block, "AI draft") + citation chips       │
│        Uncertainty (dashed) · Alternative explanations          │
└─────────────────────────────────────────────────────────────────┘
[Refer to L2] [Draft STR] [Close – no action] [Request info]
```

- **Network tab:** `streamlit-agraph` — node colour by risk, size by volume, edge width by amount; ≤ 200 nodes; time slider (`st.slider`) filters edges
- **Trace tab:** `st.status`-style step list: Plan → Tools → Evidence → Narrative → Critic ↺ → Review, with tokens & ₹
- **Report tab:** editable sections (`st.text_area`), claim table with ✓/⚠, maker-checker buttons, PDF download (`st.download_button`)

## 7. Components (helpers in `ui/components.py`)

```python
def risk_badge(p): return {"HIGH":"🔴 HIGH","MED":"🟠 MED","LOW":"🟢 LOW"}[p]
def chip(ref):     return f"<span class='chip'>{ref}</span>"
def ai_block(md):  st.markdown(f"<div class='ai-block'><small>AI draft</small><br>{md}</div>", unsafe_allow_html=True)
```

## 8. UX Rules

- Sidebar = filters & navigation only
- Wide layout (`st.set_page_config(layout="wide")`)
- Masked PII by default; "Reveal" button (role-gated, audited)
- Neutral language: "indicators", "referred", "not established"
- Empty states tell the next action
