"""Maintenance service: transactional work-order logic for the Maintenance MCP.

Unlike the read-heavy MachineService, every state-changing method here runs
inside a single explicit transaction: the ORM changes are staged and then
``commit``ed together, and the ticket is refreshed so returned timestamps reflect
the database. If anything raises before commit, the session context manager rolls
the transaction back, so a work order is never left half-written.
"""

from __future__ import annotations

from app.core.logging import get_logger
from app.models import MaintenanceTicket, Severity, TicketStatus
from app.repositories import MachineRepository, MaintenanceRepository
from app.schemas.maintenance import TicketActionDTO, TicketDTO
from app.services.exceptions import MachineNotFoundError, TicketNotFoundError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

logger = get_logger(__name__)

# A ticket is "open" (needs attention) until it is resolved or closed.
OPEN_TICKET_STATUSES = (TicketStatus.OPEN, TicketStatus.IN_PROGRESS)


class MaintenanceService:
    """Application service backing the Maintenance MCP server."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def create_work_order(
        self,
        machine_id: int,
        issue: str,
        severity: Severity = Severity.MEDIUM,
    ) -> TicketActionDTO:
        """Create a new maintenance work order (ticket) for a machine.

        Validates the machine exists, then inserts an OPEN ticket in one
        transaction.
        """
        async with self._session_factory() as session:
            machine = await MachineRepository(session).get_by_id(machine_id)
            if machine is None:
                raise MachineNotFoundError(machine_id)

            ticket = MaintenanceTicket(
                machine_id=machine_id,
                issue=issue,
                severity=severity,
                status=TicketStatus.OPEN,
            )
            ticket = await MaintenanceRepository(session).add(ticket)
            await session.commit()
            await session.refresh(ticket)

            logger.info("maintenance.work_order_created", ticket_id=ticket.ticket_id)
            return self._action(
                ticket,
                f"Work order {ticket.ticket_id} created for machine {machine_id} "
                f"(severity {severity.value}).",
            )

    async def update_ticket(
        self,
        ticket_id: int,
        *,
        issue: str | None = None,
        severity: Severity | None = None,
        status: TicketStatus | None = None,
    ) -> TicketActionDTO:
        """Partially update a ticket's issue, severity and/or status."""
        async with self._session_factory() as session:
            ticket = await self._require_ticket(session, ticket_id)

            changed: list[str] = []
            if issue is not None:
                ticket.issue = issue
                changed.append("issue")
            if severity is not None:
                ticket.severity = severity
                changed.append("severity")
            if status is not None:
                ticket.status = status
                changed.append("status")

            await session.commit()
            await session.refresh(ticket)

            fields = ", ".join(changed) if changed else "nothing"
            logger.info("maintenance.ticket_updated", ticket_id=ticket_id, changed=changed)
            return self._action(ticket, f"Ticket {ticket_id} updated ({fields}).")

    async def get_open_tickets(
        self, *, machine_id: int | None = None, engineer: str | None = None
    ) -> list[TicketDTO]:
        """List open (open/in-progress) tickets, optionally scoped to a machine
        and/or the engineer they are assigned to (powers an engineer's queue)."""
        async with self._session_factory() as session:
            tickets = await MaintenanceRepository(session).list_by_statuses(
                OPEN_TICKET_STATUSES, machine_id=machine_id, engineer=engineer
            )
            return [TicketDTO.model_validate(t) for t in tickets]

    async def get_pending_approvals(self) -> list[TicketDTO]:
        """List OPEN tickets not yet assigned to an engineer.

        These are the requests a supervisor needs to approve and assign — the
        "approval inbox" in the operator -> supervisor -> engineer workflow.
        """
        async with self._session_factory() as session:
            tickets = await MaintenanceRepository(session).list_by_statuses(
                (TicketStatus.OPEN,), unassigned=True
            )
            return [TicketDTO.model_validate(t) for t in tickets]

    async def close_ticket(
        self, ticket_id: int, *, resolution: str | None = None
    ) -> TicketActionDTO:
        """Close a ticket by setting its status to CLOSED."""
        async with self._session_factory() as session:
            ticket = await self._require_ticket(session, ticket_id)
            ticket.status = TicketStatus.CLOSED
            await session.commit()
            await session.refresh(ticket)

            note = f" Resolution: {resolution}" if resolution else ""
            logger.info("maintenance.ticket_closed", ticket_id=ticket_id)
            return self._action(ticket, f"Ticket {ticket_id} closed.{note}")

    async def assign_engineer(
        self, ticket_id: int, engineer: str
    ) -> TicketActionDTO:
        """Assign a maintenance engineer to a ticket.

        Business rule: assigning an engineer to a still-OPEN ticket moves it to
        IN_PROGRESS, reflecting that work has started.
        """
        async with self._session_factory() as session:
            ticket = await self._require_ticket(session, ticket_id)
            ticket.assigned_engineer = engineer
            if ticket.status == TicketStatus.OPEN:
                ticket.status = TicketStatus.IN_PROGRESS
            await session.commit()
            await session.refresh(ticket)

            logger.info(
                "maintenance.engineer_assigned", ticket_id=ticket_id, engineer=engineer
            )
            return self._action(
                ticket,
                f"Engineer '{engineer}' assigned to ticket {ticket_id} "
                f"(status {ticket.status.value}).",
            )

    # ---- helpers -----------------------------------------------------------
    @staticmethod
    async def _require_ticket(
        session: AsyncSession, ticket_id: int
    ) -> MaintenanceTicket:
        ticket = await MaintenanceRepository(session).get_by_id(ticket_id)
        if ticket is None:
            raise TicketNotFoundError(ticket_id)
        return ticket

    @staticmethod
    def _action(ticket: MaintenanceTicket, message: str) -> TicketActionDTO:
        return TicketActionDTO(ticket=TicketDTO.model_validate(ticket), message=message)
