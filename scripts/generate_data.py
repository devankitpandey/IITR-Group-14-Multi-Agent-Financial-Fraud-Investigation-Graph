
"""Generate the synthetic dataset (thin CLI over fraudshield.data).

Usage: python scripts/generate_data.py [--out data] [--seed 42]
"""
from __future__ import annotations
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fraudshield.core.logging import setup_logging
from fraudshield.data.dataset import main

if __name__ == "__main__":
    setup_logging()
    main()
