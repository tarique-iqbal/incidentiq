class DomainError(Exception):
    """Base class for all domain-layer errors."""


class InvalidSeverityError(DomainError):
    """Raised when a severity label or level is not recognized."""


class InvalidConfidenceError(DomainError):
    """Raised when a confidence value falls outside [0.0, 1.0]."""


class InvalidServiceNameError(DomainError):
    """Raised when a service name does not match the expected kebab-case format."""


class InvalidIncidentError(DomainError):
    """Raised when an incident is missing required content."""


class InvalidInvestigationError(DomainError):
    """Raised when an investigation is missing required content."""


class InvalidEvidenceError(DomainError):
    """Raised when evidence is missing required content."""


class InvalidFindingError(DomainError):
    """Raised when a finding is missing required content."""


class InvalidRecommendationError(DomainError):
    """Raised when a recommendation is missing required content."""


class InvalidInvestigationReportError(DomainError):
    """Raised when an investigation report is missing required content."""


class InvalidStateTransitionError(DomainError):
    """Raised when an entity transitions to a disallowed state."""
