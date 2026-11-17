
"""Unit tests: core config, exceptions, health service."""
from fraudshield.core.config import Settings, get_settings
from fraudshield.core.exceptions import FraudShieldError
from fraudshield.services.health import health_check, write_health_snapshot


def test_settings_defaults():
    s = Settings()
    assert s.flag_threshold == 0.50
    assert s.kb_dir == "data/knowledge_base"
    assert s.orchestrator == "auto"


def test_settings_env_override(monkeypatch):
    monkeypatch.setenv("FRAUDSHIELD_ORCHESTRATOR", "builtin")
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    s = Settings()
    assert s.orchestrator == "builtin"
    assert s.llm_api_key == "sk-test"


def test_get_settings_cached():
    assert get_settings() is get_settings()


def test_exception_hierarchy():
    assert issubclass(FraudShieldError, Exception)


def test_health_check_shape():
    h = health_check(Settings())
    assert h["status"] == "ok"
    assert h["dependencies"]["pandas"] is True
    assert "rag_backend" in h
    assert "deployment" in h


def test_health_snapshot_appends_jsonl(tmp_path):
    path = tmp_path / "monitoring.jsonl"
    first = write_health_snapshot(Settings(), output_path=str(path))
    second = write_health_snapshot(Settings(), output_path=str(path))

    records = path.read_text(encoding="utf-8").splitlines()
    assert len(records) == 2
    assert first["snapshot_path"] == str(path)
    assert second["deployment"]["knowledge_base_markdown_files"] >= 0
