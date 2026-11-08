"""Evaluate local knowledge-base retrieval and evidence grounding."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fraudshield.core.config import get_settings
from fraudshield.agents.rag import RAGAgent
from fraudshield.evaluation.rag_quality import write_rag_quality


if __name__ == "__main__":
    settings = get_settings()
    rag = RAGAgent(settings.kb_dir)
    print(write_rag_quality(rag, settings.reports_dir))
