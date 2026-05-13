"""
Domain events - immutable records of what happened in the system

These are the source of truth. State changes flow through events.
"""

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional
from uuid import UUID, uuid4


class EventType(str, Enum):
    """All possible domain events in the system"""

    INVOICE_SUBMITTED = "invoice.submitted"
    INVOICE_APPROVED = "invoice.approved"
    INVOICE_REJECTED = "invoice.rejected"
    INVOICE_PAID = "invoice.paid"
    INVOICE_ARCHIVED = "invoice.archived"

    APPROVAL_REQUESTED = "approval.requested"
    APPROVAL_GRANTED = "approval.granted"
    APPROVAL_DENIED = "approval.denied"

    RECONCILIATION_STARTED = "reconciliation.started"
    RECONCILIATION_COMPLETED = "reconciliation.completed"
    DISCREPANCY_DETECTED = "discrepancy.detected"


@dataclass(frozen=True)
class DomainEvent:
    """
    Base domain event - immutable record of what happened.

    Think of events as facts that happened in the past.
    They can never be changed, only new events can be added.
    """

    event_id: UUID = field(default_factory=uuid4)
    event_type: Optional[EventType] = None

    aggregate_id: Optional[UUID] = None
    aggregate_type: Optional[str] = None

    version: int = 1
    timestamp: datetime = field(default_factory=datetime.utcnow)

    data: Dict[str, Any] = field(default_factory=dict)

    metadata: Dict[str, Any] = field(default_factory=dict)
    user_id: Optional[str] = None
    correlation_id: UUID = field(default_factory=uuid4)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage"""
        result = asdict(self)
        result["event_id"] = str(self.event_id)
        result["event_type"] = self.event_type.value if self.event_type else None
        result["aggregate_id"] = str(self.aggregate_id) if self.aggregate_id else None
        result["timestamp"] = self.timestamp.isoformat()
        result["correlation_id"] = str(self.correlation_id)
        return result

    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), default=str)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DomainEvent":
        """Create from dictionary (for loading from storage)"""
        data = dict(data)
        if data.get("event_id"):
            data["event_id"] = UUID(data["event_id"])
        if data.get("aggregate_id"):
            data["aggregate_id"] = UUID(data["aggregate_id"])
        if data.get("correlation_id"):
            data["correlation_id"] = UUID(data["correlation_id"])

        if isinstance(data.get("timestamp"), str):
            data["timestamp"] = datetime.fromisoformat(data["timestamp"])

        if isinstance(data.get("event_type"), str):
            data["event_type"] = EventType(data["event_type"])

        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
