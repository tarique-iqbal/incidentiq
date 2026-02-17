from enum import StrEnum


class IncidentStatus(StrEnum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    CLOSED = "closed"


class InvestigationStatus(StrEnum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class EvidenceSource(StrEnum):
    RUNBOOK = "runbook"
    METRICS = "metrics"
    LOGS = "logs"
    KAFKA = "kafka"
    DEPLOYMENT = "deployment"
    INCIDENT_HISTORY = "incident_history"
