"""Generate a modern, visual capstone demo deck for FraudShield AI."""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

# ---- palette -------------------------------------------------------------
BG      = RGBColor(0x0B, 0x12, 0x20)   # deep navy
BG2     = RGBColor(0x11, 0x1C, 0x33)   # panel navy
CARD    = RGBColor(0x18, 0x26, 0x42)   # card
CARD_HI = RGBColor(0x1F, 0x30, 0x52)
CYAN    = RGBColor(0x22, 0xD3, 0xEE)
VIOLET  = RGBColor(0xA7, 0x8B, 0xFA)
AMBER   = RGBColor(0xFB, 0xBF, 0x24)
ROSE    = RGBColor(0xFB, 0x71, 0x85)
GREEN   = RGBColor(0x34, 0xD3, 0x99)
TEXT    = RGBColor(0xE8, 0xEE, 0xF9)
MUTED   = RGBColor(0x8F, 0x9D, 0xB8)
WHITE   = TEXT

FONT = "Segoe UI"
SW, SH = Inches(13.333), Inches(7.5)

prs = Presentation()
prs.slide_width, prs.slide_height = SW, SH
BLANK = prs.slide_layouts[6]


def slide():
    s = prs.slides.add_slide(BLANK)
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH)
    r.fill.solid(); r.fill.fore_color.rgb = BG
    r.line.fill.background()
    r.shadow.inherit = False
    return s


def box(s, x, y, w, h, fill=CARD, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08):
    b = s.shapes.add_shape(shape, x, y, w, h)
    if fill is None:
        b.fill.background()
    else:
        b.fill.solid(); b.fill.fore_color.rgb = fill
    if line is None:
        b.line.fill.background()
    else:
        b.line.color.rgb = line; b.line.width = Pt(1.25)
    b.shadow.inherit = False
    try:
        b.adjustments[0] = radius
    except Exception:
        pass
    return b


def txt(s, x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space_after=4):
    """runs: list of paragraphs; each paragraph = list of (text, size, color, bold)."""
    tb = s.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        for t, size, color, bold in para:
            r = p.add_run(); r.text = t
            f = r.font
            f.name = FONT; f.size = Pt(size); f.color.rgb = color; f.bold = bold
    return tb


def chip(s, x, y, w, label, color):
    c = box(s, x, y, w, Inches(0.34), fill=None, line=color)
    txt(s, x, y + Inches(0.015), w, Inches(0.32),
        [[(label, 12, color, True)]], align=PP_ALIGN.CENTER)
    return c


def arrow(s, x, y, w, color=CYAN):
    a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x, y, w, Inches(0.32))
    a.fill.solid(); a.fill.fore_color.rgb = color
    a.line.fill.background(); a.shadow.inherit = False
    return a


def down_arrow(s, x, y, h, color=CYAN):
    a = s.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, x, y, Inches(0.34), h)
    a.fill.solid(); a.fill.fore_color.rgb = color
    a.line.fill.background(); a.shadow.inherit = False
    return a


def title_bar(s, kicker, title, color=CYAN):
    txt(s, Inches(0.7), Inches(0.42), Inches(12), Inches(0.35),
        [[(kicker.upper(), 13, color, True)]])
    txt(s, Inches(0.7), Inches(0.72), Inches(12), Inches(0.8),
        [[(title, 34, WHITE, True)]])
    bar = box(s, Inches(0.72), Inches(1.42), Inches(0.9), Inches(0.05),
              fill=color, shape=MSO_SHAPE.RECTANGLE)


def footer(s, n):
    txt(s, Inches(11.6), Inches(7.05), Inches(1.4), Inches(0.35),
        [[(f"{n:02d}", 12, MUTED, True)]], align=PP_ALIGN.RIGHT)
    txt(s, Inches(0.7), Inches(7.05), Inches(6), Inches(0.35),
        [[("FraudShield AI — Capstone Demo", 11, MUTED, False)]])


# =========================================================== 1. TITLE
s = slide()
box(s, 0, Inches(6.9), SW, Inches(0.6), fill=BG2, shape=MSO_SHAPE.RECTANGLE)
txt(s, Inches(0.9), Inches(1.15), Inches(11.5), Inches(0.4),
    [[("AI-POWERED FINANCIAL CRIME INVESTIGATION", 15, CYAN, True)]])
txt(s, Inches(0.85), Inches(1.7), Inches(11.8), Inches(1.9),
    [[("FraudShield AI", 66, WHITE, True)]])
txt(s, Inches(0.9), Inches(3.15), Inches(11.3), Inches(0.9),
    [[("A multi-agent copilot that detects fraud, gathers cited evidence, "
       "and drafts investigation reports — fully offline.", 20, MUTED, False)]])
for i, (label, col) in enumerate([("Multi-Agent", CYAN), ("RAG + FAISS", VIOLET),
                                  ("Graph Analytics", AMBER), ("Explainable", GREEN)]):
    chip(s, Inches(0.9) + i * Inches(2.05), Inches(4.35), Inches(1.85), label, col)
txt(s, Inches(0.9), Inches(5.6), Inches(11), Inches(0.4),
    [[("Capstone Final Demo  •  IIT Roorkee", 16, TEXT, True)]])
txt(s, Inches(0.9), Inches(6.0), Inches(11), Inches(0.4),
    [[("Demo: live Streamlit dashboard + reproducible evaluation on a synthetic banking dataset",
       13, MUTED, False)]])

# =========================================================== 2. PROBLEM
s = slide()
title_bar(s, "The problem", "Fraud hides in connected behavior — rules alone miss it")
items = [
    ("Pattern", "Layering & pass-through", "Funds hop across accounts in hours — each hop looks innocent in isolation.", CYAN),
    ("Scale", "1000s of transactions", "Manual review of every alert is impossible; analysts drown in false positives.", VIOLET),
    ("Trust", "Black-box scores", "A risk number without cited evidence can't support a compliance decision.", AMBER),
]
for i, (tag, head, body, col) in enumerate(items):
    x = Inches(0.7) + i * Inches(4.12)
    box(s, x, Inches(1.95), Inches(3.85), Inches(3.15), fill=CARD)
    box(s, x, Inches(1.95), Inches(3.85), Inches(0.09), fill=col, shape=MSO_SHAPE.RECTANGLE)
    txt(s, x + Inches(0.3), Inches(2.25), Inches(3.3), Inches(0.4),
        [[(tag.upper(), 13, col, True)]])
    txt(s, x + Inches(0.3), Inches(2.7), Inches(3.3), Inches(0.9),
        [[(head, 21, WHITE, True)]])
    txt(s, x + Inches(0.3), Inches(3.6), Inches(3.3), Inches(1.3),
        [[(body, 14, MUTED, False)]])
box(s, Inches(0.7), Inches(5.45), Inches(12.0), Inches(1.15), fill=CARD_HI, line=ROSE)
txt(s, Inches(1.0), Inches(5.62), Inches(11.4), Inches(0.85),
    [[("Goal:  ", 17, ROSE, True),
      ("detect fraud like an investigator — combine transactions, account networks, and domain "
       "knowledge, and produce an auditable, evidence-cited report.", 17, TEXT, False)]],
    anchor=MSO_ANCHOR.MIDDLE)
footer(s, 2)

# =========================================================== 3. SOLUTION AT A GLANCE
s = slide()
title_bar(s, "The solution", "One case in → one evidence-backed report out")
steps = [
    ("INPUT", "Transactions + accounts\n(synthetic bank dataset)", CYAN),
    ("DETECT", "ML risk scoring + rules\nXGBoost / scikit-learn", VIOLET),
    ("INVESTIGATE", "Multi-agent pipeline\ncoordinated on CaseState", AMBER),
    ("REPORT", "Markdown case report\nwith citations (FRD-XXXX)", GREEN),
]
y = Inches(2.6)
for i, (tag, body, col) in enumerate(steps):
    x = Inches(0.7) + i * Inches(3.2)
    box(s, x, y, Inches(2.75), Inches(2.15), fill=CARD)
    box(s, x, y, Inches(2.75), Inches(0.09), fill=col, shape=MSO_SHAPE.RECTANGLE)
    txt(s, x + Inches(0.25), y + Inches(0.25), Inches(2.3), Inches(0.35),
        [[(tag, 13, col, True)]])
    txt(s, x + Inches(0.25), y + Inches(0.75), Inches(2.3), Inches(1.2),
        [[(line, 15, TEXT, False)] for line in body.split("\n")])
    if i < 3:
        arrow(s, x + Inches(2.8), y + Inches(0.92), Inches(0.38))
txt(s, Inches(0.7), Inches(5.25), Inches(12), Inches(1.2),
    [[("Runs 100% offline — no API keys, no external models. Optional plug-ins "
       "(LLM via OpenRouter, FAISS, LangGraph) are used when installed, with "
       "built-in fallbacks otherwise.", 15, MUTED, False)]])
footer(s, 3)

# =========================================================== 4. ARCHITECTURE
s = slide()
title_bar(s, "Architecture", "Six agents, one shared CaseState")
agents = [
    ("1. Transaction\nAnalysis", "features, rules,\nML scoring", CYAN),
    ("2. Graph / Network", "NetworkX link\nanalysis, mules", AMBER),
    ("3. Evidence / RAG", "FAISS retrieval,\ncited passages", VIOLET),
    ("4. Risk Scoring", "combines signals\n→ risk tier", ROSE),
    ("5. Critic", "gaps, contradictions,\ncitation check", GREEN),
    ("6. Report", "human-reviewable\ncase report", CYAN),
]
y = Inches(2.0)
for i, (name, body, col) in enumerate(agents):
    x = Inches(0.62) + i * Inches(2.1)
    box(s, x, y, Inches(1.85), Inches(1.85), fill=CARD, line=col)
    txt(s, x, y + Inches(0.18), Inches(1.85), Inches(0.8),
        [[(name, 14, WHITE, True)]], align=PP_ALIGN.CENTER)
    txt(s, x, y + Inches(1.0), Inches(1.85), Inches(0.75),
        [[(body, 11.5, MUTED, False)]], align=PP_ALIGN.CENTER)
    if i < 5:
        arrow(s, x + Inches(1.87), y + Inches(0.78), Inches(0.22), color=MUTED)
down_arrow(s, Inches(6.5), Inches(3.95), Inches(0.5), color=VIOLET)
box(s, Inches(1.6), Inches(4.6), Inches(10.1), Inches(1.05), fill=CARD_HI, line=VIOLET)
txt(s, Inches(1.6), Inches(4.72), Inches(10.1), Inches(0.4),
    [[("CaseState — typed Pydantic object", 15, VIOLET, True)]], align=PP_ALIGN.CENTER)
txt(s, Inches(1.6), Inches(5.15), Inches(10.1), Inches(0.4),
    [[("every read/write is traced and versioned; agents never share raw prompts",
       12.5, MUTED, False)]], align=PP_ALIGN.CENTER)
txt(s, Inches(0.7), Inches(6.05), Inches(12), Inches(0.6),
    [[("Optional LangGraph orchestration; deterministic offline pipeline is the default.",
       13, MUTED, False)]], align=PP_ALIGN.CENTER)
footer(s, 4)

# =========================================================== 5. AGENTS DETAIL
s = slide()
title_bar(s, "How it works", "Each agent does one job, verifiably")
rows = [
    ("Transaction Analysis", " engineers velocity, round-amount, and hour-of-day features; rules + ML score each transaction", CYAN),
    ("Graph / Network", " builds the account graph; flags shared devices, pass-through chains, mule clusters", AMBER),
    ("Evidence / RAG", " answers investigation questions from a curated KB of FinCEN-style typologies — with citations", VIOLET),
    ("Risk Scoring", " fuses model + graph + evidence signals into a single explainable risk tier", ROSE),
    ("Critic", " attacks the draft: missing evidence, contradictions, weak citations — sends it back", GREEN),
    ("Report", " emits a clean Markdown report (FRD-XXXX) ready for human review", CYAN),
]
y = Inches(1.95)
for i, (name, body, col) in enumerate(rows):
    yy = y + i * Inches(0.82)
    box(s, Inches(0.7), yy, Inches(3.1), Inches(0.7), fill=CARD, line=col)
    txt(s, Inches(0.7), yy, Inches(3.1), Inches(0.7),
        [[(name, 15, WHITE, True)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    txt(s, Inches(4.05), yy, Inches(8.6), Inches(0.7),
        [[(body, 14.5, TEXT, False)]], anchor=MSO_ANCHOR.MIDDLE)
footer(s, 5)

# =========================================================== 6. RAG + FAISS
s = slide()
title_bar(s, "Spotlight — RAG with FAISS", "Domain knowledge, retrieved with citations", VIOLET)
flow = [
    ("Knowledge base", "14 curated sections\n(3 sources)", CYAN),
    ("TF-IDF vectors", "sklearn vectorizer\nper section", CYAN),
    ("Normalize + index", "L2-normalized →\nFAISS IndexFlatIP", VIOLET),
    ("Top-k search", "exact inner product\n= cosine similarity", VIOLET),
    ("Evidence items", "source + excerpt +\nclaim keywords", GREEN),
]
y = Inches(2.35)
for i, (head, body, col) in enumerate(flow):
    x = Inches(0.55) + i * Inches(2.53)
    box(s, x, y, Inches(2.28), Inches(1.9), fill=CARD, line=col)
    txt(s, x + Inches(0.15), y + Inches(0.2), Inches(2.0), Inches(0.6),
        [[(head, 15, WHITE, True)]], align=PP_ALIGN.CENTER)
    txt(s, x + Inches(0.15), y + Inches(0.85), Inches(2.0), Inches(0.9),
        [[(line, 12, MUTED, False)] for line in body.split("\n")], align=PP_ALIGN.CENTER)
    if i < 4:
        arrow(s, x + Inches(2.3), y + Inches(0.8), Inches(0.22), color=col)
box(s, Inches(0.7), Inches(4.75), Inches(12.0), Inches(1.5), fill=CARD_HI)
txt(s, Inches(1.0), Inches(4.95), Inches(11.4), Inches(0.5),
    [[("Live check:  ", 15, VIOLET, True),
      ('query "rapid pass-through layering indicators"', 15, TEXT, False)]])
txt(s, Inches(1.0), Inches(5.45), Inches(11.4), Inches(0.7),
    [[("→ returns “Rapid pass-through (layering)” from the FinCEN-style typologies, "
       "backend: faiss, exact-match confidence thresholded at cosine ≥ 0.05.", 14, MUTED, False)]])
footer(s, 6)

# =========================================================== 7. DEMO
s = slide()
title_bar(s, "Live demo", "From dataset to case report in one click", AMBER)
demo = [
    ("1", "Pick an account", "Streamlit dashboard: transactions, accounts, and alert queue", CYAN),
    ("2", "Run investigation", "full pipeline executes; agents traced step-by-step", VIOLET),
    ("3", "Inspect evidence", "RAG screen shows backend (faiss) + retrieved citations", AMBER),
    ("4", "Review report", "FRD-XXXX markdown report: findings, evidence, recommended actions", GREEN),
]
y = Inches(2.1)
for i, (n, head, body, col) in enumerate(demo):
    yy = y + i * Inches(1.12)
    box(s, Inches(0.7), yy, Inches(0.85), Inches(0.85), fill=col, shape=MSO_SHAPE.OVAL)
    txt(s, Inches(0.7), yy, Inches(0.85), Inches(0.85),
        [[(n, 22, BG, True)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    txt(s, Inches(1.8), yy - Inches(0.02), Inches(4.6), Inches(0.9),
        [[(head, 18, WHITE, True)]], anchor=MSO_ANCHOR.MIDDLE)
    txt(s, Inches(6.4), yy - Inches(0.02), Inches(6.3), Inches(0.9),
        [[(body, 14, MUTED, False)]], anchor=MSO_ANCHOR.MIDDLE)
txt(s, Inches(0.7), Inches(6.6), Inches(12), Inches(0.5),
    [[("localhost:8501 — running now ▶", 15, AMBER, True)]])
footer(s, 7)

# =========================================================== 8. EVALUATION
s = slide()
title_bar(s, "Evaluation", "Benchmarked against the proposal's A/B/C design", GREEN)
cols = [
    ("System A", "Transaction-only baseline\nrules + scikit-learn", "Precision / Recall / F1 / FPR", CYAN),
    ("System B", "A + graph analytics\nNetworkX linked patterns", "Incremental detection of rings", AMBER),
    ("System C", "FraudShield AI\nB + RAG + multi-agent", "Evidence completeness, citation correctness, time & cost", VIOLET),
]
for i, (head, body, metric, col) in enumerate(cols):
    x = Inches(0.7) + i * Inches(4.12)
    box(s, x, Inches(1.95), Inches(3.85), Inches(2.5), fill=CARD, line=col)
    txt(s, x + Inches(0.3), Inches(2.2), Inches(3.25), Inches(0.4),
        [[(head, 17, col, True)]])
    txt(s, x + Inches(0.3), Inches(2.75), Inches(3.25), Inches(0.8),
        [[(line, 13.5, TEXT, False)] for line in body.split("\n")])
    txt(s, x + Inches(0.3), Inches(3.65), Inches(3.25), Inches(0.7),
        [[("Tests: ", 12.5, MUTED, True), (metric, 12.5, MUTED, False)]])
box(s, Inches(0.7), Inches(4.8), Inches(12.0), Inches(1.7), fill=CARD_HI)
txt(s, Inches(1.0), Inches(4.98), Inches(11.4), Inches(0.4),
    [[("Artifacts in repo:", 14, GREEN, True)]])
txt(s, Inches(1.0), Inches(5.4), Inches(11.4), Inches(1.0),
    [[("reports/evaluation.json  •  reports/model_comparison.json  •  reports/rag_quality.json  •  "
       "reports/monitoring.jsonl  •  sample report FRD-0007.md — all reproducible via scripts/run_evaluation.py",
       13, TEXT, False)]])
footer(s, 8)

# =========================================================== 9. CONTROLS / TRUST
s = slide()
title_bar(s, "Trust & controls", "Built for audit, not just accuracy", ROSE)
ctrls = [
    ("Deterministic core", "Offline pipeline needs no keys or network; results reproducible run-to-run.", CYAN),
    ("Untrusted evidence", "Retrieved KB text is wrapped as base64 data — can never hijack prompts.", VIOLET),
    ("Full tracing", "Every agent read/write on CaseState is logged for audit (reports/monitoring.jsonl).", AMBER),
    ("Graceful fallback", "No FAISS? TF-IDF. No LLM? Deterministic agents. The demo never breaks.", GREEN),
]
for i, (head, body, col) in enumerate(ctrls):
    x = Inches(0.7) + (i % 2) * Inches(6.15)
    y = Inches(2.0) + (i // 2) * Inches(2.15)
    box(s, x, y, Inches(5.85), Inches(1.9), fill=CARD, line=col)
    txt(s, x + Inches(0.3), y + Inches(0.22), Inches(5.25), Inches(0.4),
        [[(head, 17, WHITE, True)]])
    txt(s, x + Inches(0.3), y + Inches(0.75), Inches(5.25), Inches(1.0),
        [[(body, 14, MUTED, False)]])
footer(s, 9)

# =========================================================== 10. CLOSE
s = slide()
txt(s, Inches(0.9), Inches(2.1), Inches(11.5), Inches(1.2),
    [[("FraudShield AI", 54, WHITE, True)]])
txt(s, Inches(0.9), Inches(3.35), Inches(11.5), Inches(1.0),
    [[("Investigation-grade fraud detection: multi-agent, evidence-cited, "
       "explainable — and fully offline.", 20, MUTED, False)]])
for i, (label, col) in enumerate([("Detect", CYAN), ("Investigate", VIOLET),
                                  ("Cite", AMBER), ("Report", GREEN)]):
    chip(s, Inches(0.9) + i * Inches(2.05), Inches(4.5), Inches(1.85), label, col)
txt(s, Inches(0.9), Inches(5.7), Inches(11.5), Inches(0.5),
    [[("Thank you — questions?", 22, WHITE, True)]])
txt(s, Inches(0.9), Inches(6.3), Inches(11.5), Inches(0.4),
    [[("Live demo: http://localhost:8501", 14, CYAN, True)]])

out = "Docs/FraudShield_Capstone_Demo.pptx"
prs.save(out)
print("saved:", out, "slides:", len(prs.slides._sldIdLst))
