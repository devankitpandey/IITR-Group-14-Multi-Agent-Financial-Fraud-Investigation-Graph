"""Comparable transaction-level baselines for the held-out development split."""
from __future__ import annotations

import json
import os
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, precision_score,
                             recall_score, f1_score, roc_auc_score)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ..features.engineering import FEATURES, engineer


def _measure(name, estimator, x_train, y_train, x_test, y_test):
    started = time.perf_counter()
    estimator.fit(x_train, y_train)
    fit_seconds = time.perf_counter() - started
    started = time.perf_counter()
    probabilities = estimator.predict_proba(x_test)[:, 1]
    predict_seconds = time.perf_counter() - started
    predictions = probabilities >= 0.5

    if name == "Logistic Regression":
        importance = np.abs(estimator[-1].coef_[0])
    else:
        importance = estimator.feature_importances_
    top_features = sorted(zip(FEATURES, importance), key=lambda pair: pair[1],
                          reverse=True)[:8]
    return {
        "name": name,
        "status": "available",
        "threshold": 0.5,
        "precision": float(precision_score(y_test, predictions, zero_division=0)),
        "recall": float(recall_score(y_test, predictions, zero_division=0)),
        "f1": float(f1_score(y_test, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, probabilities)),
        "average_precision": float(average_precision_score(y_test, probabilities)),
        "fit_seconds": round(fit_seconds, 4),
        "predict_seconds": round(predict_seconds, 4),
        "top_features": [
            {"feature": feature, "importance": float(value)}
            for feature, value in top_features
        ],
    }


def compare_models(train: pd.DataFrame, holdout: pd.DataFrame) -> dict:
    """Compare LR, random forest, and XGBoost on identical engineered features.

    XGBoost is an optional research dependency. Its absence is reported in the
    result instead of substituting a different model under its name.
    """
    # engineer() re-sorts rows by time, so labels must come from the engineered frames
    # (otherwise features and labels can be misaligned when timestamps tie).
    if "eval_exclude" in holdout.columns:
        holdout = holdout[~holdout["eval_exclude"].astype(bool)]
    eng_train, eng_test = engineer(train.copy()), engineer(holdout.copy())
    x_train = eng_train[FEATURES].replace([np.inf, -np.inf], np.nan).fillna(0)
    x_test = eng_test[FEATURES].replace([np.inf, -np.inf], np.nan).fillna(0)
    y_train = (eng_train["scenario"] != "normal").astype(int).to_numpy()
    y_test = (eng_test["scenario"] != "normal").astype(int).to_numpy()
    if len(np.unique(y_train)) != 2 or len(np.unique(y_test)) != 2:
        raise ValueError("train and holdout must each contain both classes")

    models = [
        ("Logistic Regression", make_pipeline(
            StandardScaler(), LogisticRegression(
                class_weight="balanced", max_iter=1000, random_state=0))),
        ("Random Forest", RandomForestClassifier(
            n_estimators=160, class_weight="balanced_subsample",
            random_state=0, n_jobs=-1)),
    ]
    results = [
        _measure(name, model, x_train, y_train, x_test, y_test)
        for name, model in models
    ]

    try:
        from xgboost import XGBClassifier
    except ImportError:
        results.append({
            "name": "XGBoost",
            "status": "unavailable",
            "reason": "Install the research extras with: pip install -e .[research]",
        })
    else:
        positives = int(y_train.sum())
        negatives = len(y_train) - positives
        xgb = XGBClassifier(
            n_estimators=160, max_depth=4, learning_rate=0.05,
            subsample=0.9, colsample_bytree=0.9,
            scale_pos_weight=negatives / max(positives, 1),
            eval_metric="logloss", random_state=0, n_jobs=1,
        )
        results.append(_measure("XGBoost", xgb, x_train, y_train, x_test, y_test))

    return {
        "holdout_transactions": int(len(holdout)),
        "positive_rate": float(y_test.mean()),
        "threshold_policy": "fixed probability threshold of 0.50",
        "features": list(FEATURES),
        "models": results,
    }


def write_model_comparison(train: pd.DataFrame, holdout: pd.DataFrame,
                           reports_dir: str = "reports") -> dict:
    result = compare_models(train, holdout)
    os.makedirs(reports_dir, exist_ok=True)
    path = os.path.join(reports_dir, "model_comparison.json")
    with open(path, "w", encoding="utf-8") as output:
        json.dump(result, output, indent=2)
    result["report_path"] = path
    return result
