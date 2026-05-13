"""
Aggregate roots - consistency boundaries for the domain

An aggregate is responsible for enforcing its own business rules.
It's the only way to modify the underlying entities.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
from uuid import UUID, uuid4

from .events import DomainEvent, EventType
from .money import Money


@dataclass
class Invoice:
    """
    Invoice aggregate - manages invoice lifecycle

    Responsibilities:
    - Validate invoice data
    - Enforce business rules
    - Record state changes as events
    """

    invoice_id: UUID = field(default_factory=uuid4)

    vendor: Optional[str] = None
    amount: Optional[Money] = None
    category: Optional[str] = None
    description: str = ""

    status: str = "pending"

    created_at: datetime = field(default_factory=datetime.utcnow)
    approved_at: Optional[datetime] = None
    paid_at: Optional[datetime] = None

    version: int = 0
    approved_by: Optional[str] = None
    approval_level: Optional[str] = None

    changes: List[DomainEvent] = field(default_factory=list, init=False, repr=False)

    @classmethod
    def create(
        cls,
        vendor: str,
        amount: Money,
        category: str,
        description: str,
        user_id: str,
    ) -> "Invoice":
        """Factory method - creates a new invoice"""
        if not vendor or vendor.strip() == "":
            raise ValueError("Vendor name is required")

        if not amount or not amount.is_positive():
            raise ValueError("Invoice amount must be positive")

        if not category or category.strip() == "":
            raise ValueError("Category is required")

        invoice_id = uuid4()
        invoice = cls(
            invoice_id=invoice_id,
            vendor=vendor.strip(),
            amount=amount,
            category=category.strip(),
            description=description.strip() if description else "",
            version=0,
        )

        event = DomainEvent(
            aggregate_id=invoice_id,
            aggregate_type="Invoice",
            event_type=EventType.INVOICE_SUBMITTED,
            version=1,
            user_id=user_id,
            data={
                "vendor": invoice.vendor,
                "amount": str(amount.amount),
                "currency": amount.currency.value,
                "category": invoice.category,
                "description": invoice.description,
            },
        )

        invoice.changes.append(event)
        invoice.version = 1

        return invoice

    def approve(self, user_id: str, approval_level: str) -> None:
        """Approve the invoice"""
        if self.status != "pending":
            raise ValueError(
                f"Cannot approve invoice in '{self.status}' status. "
                f"Only 'pending' invoices can be approved."
            )

        event = DomainEvent(
            aggregate_id=self.invoice_id,
            aggregate_type="Invoice",
            event_type=EventType.INVOICE_APPROVED,
            version=self.version + 1,
            user_id=user_id,
            data={
                "approval_level": approval_level,
            },
        )

        self.status = "approved"
        self.approved_by = user_id
        self.approval_level = approval_level
        self.approved_at = datetime.utcnow()
        self.version += 1

        self.changes.append(event)

    def reject(self, user_id: str, reason: str) -> None:
        """Reject the invoice"""
        if self.status != "pending":
            raise ValueError(
                f"Cannot reject invoice in '{self.status}' status. "
                f"Only 'pending' invoices can be rejected."
            )

        event = DomainEvent(
            aggregate_id=self.invoice_id,
            aggregate_type="Invoice",
            event_type=EventType.INVOICE_REJECTED,
            version=self.version + 1,
            user_id=user_id,
            data={
                "reason": reason,
            },
        )

        self.status = "rejected"
        self.version += 1
        self.changes.append(event)

    def mark_paid(self, user_id: str, paid_at: Optional[datetime] = None) -> None:
        """Mark invoice as paid"""
        if self.status != "approved":
            raise ValueError(
                f"Cannot pay invoice in '{self.status}' status. "
                f"Only 'approved' invoices can be paid."
            )

        paid_at = paid_at or datetime.utcnow()

        event = DomainEvent(
            aggregate_id=self.invoice_id,
            aggregate_type="Invoice",
            event_type=EventType.INVOICE_PAID,
            version=self.version + 1,
            user_id=user_id,
            data={
                "paid_at": paid_at.isoformat(),
            },
        )

        self.status = "paid"
        self.paid_at = paid_at
        self.version += 1
        self.changes.append(event)

    def archive(self, user_id: str) -> None:
        """Archive the invoice"""
        if self.status not in ["paid", "rejected"]:
            raise ValueError(
                f"Can only archive paid or rejected invoices, current status: {self.status}"
            )

        event = DomainEvent(
            aggregate_id=self.invoice_id,
            aggregate_type="Invoice",
            event_type=EventType.INVOICE_ARCHIVED,
            version=self.version + 1,
            user_id=user_id,
            data={},
        )

        self.status = "archived"
        self.version += 1
        self.changes.append(event)

    def get_uncommitted_changes(self) -> List[DomainEvent]:
        """Get events that haven't been persisted yet"""
        return self.changes

    def mark_changes_committed(self) -> None:
        """After events are saved, clear the change list"""
        self.changes = []

    def is_pending(self) -> bool:
        return self.status == "pending"

    def is_approved(self) -> bool:
        return self.status == "approved"

    def is_paid(self) -> bool:
        return self.status == "paid"

    def requires_approval(self, threshold: Money) -> bool:
        """Check if this invoice requires approval"""
        if self.amount is None:
            raise ValueError("Invoice amount is required")
        return self.amount >= threshold

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization"""
        return {
            "invoice_id": str(self.invoice_id),
            "vendor": self.vendor,
            "amount": self.amount.to_dict() if self.amount else None,
            "category": self.category,
            "description": self.description,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "paid_at": self.paid_at.isoformat() if self.paid_at else None,
            "version": self.version,
            "approved_by": self.approved_by,
            "approval_level": self.approval_level,
        }
