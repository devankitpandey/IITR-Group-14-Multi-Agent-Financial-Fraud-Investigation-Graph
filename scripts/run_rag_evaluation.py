"""Evaluate local knowledge-base retrieval and evidence grounding."""
from __future__ import annotations

import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "src"))
sys.path.insert(0, _ROOT)

from fraudshield.core.config import get_settings
from fraudshield.agents.rag import RAGAgent
from fraudshield.evaluation.rag_quality import write_rag_quality


if __name__ == "__main__":
    settings = get_settings()
    rag = RAGAgent(settings.kb_dir)
    print(write_rag_quality(rag, settings.reports_dir))
