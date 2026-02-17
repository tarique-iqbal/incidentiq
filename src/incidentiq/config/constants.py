"""Cross-cutting constants shared across layers.

Domain-level enumerations (severity, status, etc.) live in `domain/enums.py`, not here.
This module holds operational defaults and limits that don't belong to any single layer.
"""

SERVICE_NAME = "incidentiq"

DEFAULT_REQUEST_TIMEOUT_SECONDS = 30
DEFAULT_TOOL_TIMEOUT_SECONDS = 15

MAX_AGENT_ITERATIONS = 10
MAX_TOKEN_BUDGET = 50_000
