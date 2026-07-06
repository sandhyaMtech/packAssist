"""Domain-level exceptions for the service layer.

These are transport-agnostic: the MCP tool layer catches them and converts them
into MCP tool errors, while the (future) HTTP layer could map them to 404s. The
service never imports FastAPI or MCP, keeping the dependency direction clean.
"""

from __future__ import annotations


class DomainError(Exception):
    """Base class for expected, user-facing domain errors."""


class MachineNotFoundError(DomainError):
    """Raised when a machine id does not exist."""

    def __init__(self, machine_id: int) -> None:
        self.machine_id = machine_id
        super().__init__(f"Machine {machine_id} was not found.")


class TicketNotFoundError(DomainError):
    """Raised when a maintenance ticket id does not exist."""

    def __init__(self, ticket_id: int) -> None:
        self.ticket_id = ticket_id
        super().__init__(f"Maintenance ticket {ticket_id} was not found.")


class ModelNotTrainedError(DomainError):
    """Raised when a prediction is requested but no trained model artifact exists."""

    def __init__(self) -> None:
        super().__init__(
            "Failure-prediction model is not available. Train it with "
            "`python -m app.ml.train`."
        )
