"""One module per dashboard screen. Each exposes render(ctx)."""

PAGES = {}

from . import dashboard
PAGES['1 · Executive Dashboard'] = dashboard.render
from . import monitoring
PAGES['2 · Transaction Monitoring'] = monitoring.render
from . import graph
PAGES['3 · Graph Intelligence'] = graph.render
from . import workflow
PAGES['4 · Multi-Agent Workflow'] = workflow.render
from . import rag_kb
PAGES['5 · Fraud Knowledge Base (RAG)'] = rag_kb.render
from . import risk
PAGES['6 · Risk & Explainability'] = risk.render
from . import critic
PAGES['7 · Critic & Evidence Validation'] = critic.render
from . import report
PAGES['8 · Investigation Report'] = report.render
from . import performance
PAGES['9 · Model Performance'] = performance.render
from . import review
PAGES['10 · Investigator Review'] = review.render
