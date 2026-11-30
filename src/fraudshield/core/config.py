
"""Central configuration with safe defaults (proposal §Controls).

Settings are validated by pydantic-settings and can be overridden via
environment variables or a `.env` file in the project root. Secrets
(e.g. OPENROUTER_API_KEY) are never hard-coded here; copy `.env.example`
to `.env` for local development.
"""
from __future__ import annotations
from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8",
                                      extra="ignore", populate_by_name=True)

    # synthetic data generation
    random_seed: int = 42
    n_accounts: int = 500
    n_normal_tx: int = 9500
    # injected scenarios (counts are per-scenario cases)
    n_passthrough: int = 40
    n_circular: int = 25
    n_spike: int = 35
    n_lookalike: int = 30

    # detection
    iso_contamination: float = 0.05
    flag_threshold: float = 0.50      # probability/score above which a tx is flagged

    # graph
    case_window_hours: float = 72.0
    min_case_edges: int = 2
    # trained graph-intelligence model (plane 1 artefact; see scripts/train_graph_model.py)
    graph_model_path: str = Field(default="models/graph_intel/graph_model.joblib",
                                  validation_alias="FRAUDSHIELD_GRAPH_MODEL_PATH")
    use_graph_model: bool = Field(default=True, validation_alias="FRAUDSHIELD_USE_GRAPH_MODEL")

    # orchestration controls (bounded retries/timeouts/budget)
    max_critic_retries: int = 2
    case_timeout_seconds: float = 120.0
    max_llm_tokens_per_case: int = 4000
    orchestrator: str = Field(default="auto", validation_alias="FRAUDSHIELD_ORCHESTRATOR")

    # data source: "synthetic" (data/transactions.csv) or "processed" (notebook 02 output)
    data_source: Literal["synthetic", "processed"] = Field(
        default="synthetic", validation_alias="FRAUDSHIELD_DATA_SOURCE")
    processed_dir: str = Field(default="datasets/processed", validation_alias="FRAUDSHIELD_PROCESSED_DIR")
    processed_dataset: str = Field(default="amlworld", validation_alias="FRAUDSHIELD_PROCESSED_DATASET")

    # paths
    data_dir: str = Field(default="data", validation_alias="FRAUDSHIELD_DATA_DIR")
    kb_dir: str = "data/knowledge_base"
    reports_dir: str = "reports"

    # optional LLM (OpenRouter-compatible). If absent, template fallbacks are used.
    llm_api_key: str = Field(default="", validation_alias="OPENROUTER_API_KEY")
    llm_base_url: str = Field(default="https://openrouter.ai/api/v1",
                              validation_alias="OPENROUTER_BASE_URL")
    llm_model: str = Field(default="openai/gpt-4o-mini", validation_alias="FRAUDSHIELD_MODEL")

    # logging
    log_level: str = Field(default="INFO", validation_alias="FRAUDSHIELD_LOG_LEVEL")


@lru_cache
def get_settings() -> Settings:
    return Settings()
