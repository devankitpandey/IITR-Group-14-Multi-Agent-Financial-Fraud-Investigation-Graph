"""Compare classic classifiers on the synthetic development/holdout split."""
from __future__ import annotations

import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "src"))
sys.path.insert(0, _ROOT)

from fraudshield.core.config import get_settings
from fraudshield.services.investigation import load_data
from fraudshield.evaluation.model_comparison import write_model_comparison


if __name__ == "__main__":
    settings = get_settings()
    data = load_data(settings.data_dir, settings)
    train = data[data["split"] == "dev"]
    holdout = data[data["split"] == "holdout"]
    print(write_model_comparison(train, holdout, settings.reports_dir))
