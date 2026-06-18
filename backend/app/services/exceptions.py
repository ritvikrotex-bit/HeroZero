"""Domain-level service exceptions, mapped to HTTP status codes in the API layer."""
from __future__ import annotations


class EntityNotFoundError(Exception):
    """A referenced entity does not exist (-> 404)."""

    def __init__(self, entity: str, entity_id: object):
        super().__init__(f"{entity} {entity_id} not found")
        self.entity = entity
        self.entity_id = entity_id


class DomainValidationError(Exception):
    """A business rule was violated (-> 422)."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message
