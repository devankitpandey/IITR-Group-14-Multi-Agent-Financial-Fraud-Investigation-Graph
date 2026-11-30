
"""Service layer: facades shared by the CLI, the Streamlit UI, and any
future API. Keeps orchestration wiring out of presentation code."""
from .investigation import InvestigationService, load_data, investigate_case
from .health import health_check

__all__ = ["InvestigationService", "load_data", "investigate_case", "health_check"]
