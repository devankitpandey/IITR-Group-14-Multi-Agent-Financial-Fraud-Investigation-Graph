"""Backward-compatible entry point (pre-src-layout).

Prefer: python -m streamlit run src/fraudshield/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from fraudshield.ui.app import main

main()
