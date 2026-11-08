"""Domain errors. The API layer maps these to HTTP status codes."""
from __future__ import annotations


class DomainError(Exception):
    """Base class for rule violations the user can act on."""

    code = "domain_error"

    def __init__(self, message: str, **details: object) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class InvalidTransition(DomainError):
    code = "invalid_transition"


class ValidationFailed(DomainError):
    code = "validation_failed"


class DuplicateAward(DomainError):
    """Raised when an XP award with an existing idempotency key is recorded again."""

    code = "duplicate_award"


class PriorityLimit(DomainError):
    code = "priority_limit"
