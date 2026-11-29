
"""Evaluate System A (transaction-only), B (+graph), C (full multi-agent stack)
on the same held-out labeled scenarios. Writes reports/evaluation.json.

Thin CLI over fraudshield.evaluation.
"""
from __future__ import annotations
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "src"))
sys.path.insert(0, _ROOT)

from fraudshield.core.logging import setup_logging
from fraudshield.evaluation.runner import main

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    setup_logging()
    main()
