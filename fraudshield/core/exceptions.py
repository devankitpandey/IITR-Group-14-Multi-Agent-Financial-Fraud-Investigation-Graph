
"""Centralized exception hierarchy for FraudShield AI.

All domain errors derive from FraudShieldError so callers (CLI, UI, future
API) can catch a single base class and map it to a meaningful user-facing
message instead of leaking raw tracebacks.
"""
from __future__ import annotations


class FraudShieldError(Exception):
    """Base class for all FraudShield domain errors."""

    def __init__(self, message: str, *, detail: dict | None = None):
        super().__init__(message)
        self.message = message
        self.detail = detail or {}


class ConfigurationError(FraudShieldError):
    """Invalid or missing configuration."""


class DatasetError(FraudShieldError):
    """Synthetic dataset could not be generated or loaded."""


class AgentError(FraudShieldError):
    """An individual agent failed during execution."""


class OrchestrationError(FraudShieldError):
    """The supervisor/orchestration layer failed."""
