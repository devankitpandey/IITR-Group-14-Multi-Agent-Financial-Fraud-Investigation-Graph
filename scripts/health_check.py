"""Print and persist a deployment health snapshot."""
from __future__ import annotations

import json
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "src"))
sys.path.insert(0, _ROOT)

from fraudshield.core.config import get_settings
from fraudshield.agents.rag import RAGAgent
from fraudshield.services.health import write_health_snapshot


if __name__ == "__main__":
    settings = get_settings()
    rag = RAGAgent(settings.kb_dir)
    print(json.dumps(write_health_snapshot(settings, rag=rag), indent=2))
