"""Tests for Invoice aggregate"""

from datetime import datetime

import pytest

from libs.domain.aggregates import Invoice
from libs.domain.events import EventType
from libs.domain.money import Currency, Money


class TestInvoiceCreation:
    """Test invoice creation"""

    def test_create_valid_invoice(self):
        """Create valid invoice"""
        invoice = Invoice.create(
            vendor="AWS",
            amount=Money("1000", Currency.USD),
            category="Infrastructure",
            description="Cloud services",
            user_id="admin",
        )

        assert invoice.vendor == "AWS"
        assert invoice.amount == Money("1000", Currency.USD)
        assert invoice.status == "pending"
        assert len(invoice.changes) == 1
        assert invoice.changes[0].event_type == EventType.INVOICE_SUBMITTED

    def test_reject_empty_vendor(self):
        """Reject empty vendor"""
        with pytest.raises(ValueError):
            Invoice.create(
                vendor="",
                amount=Money("1000", Currency.USD),
                category="Infrastructure",
                description="",
                user_id="admin",
            )

    def test_reject_negative_amount(self):
        """Reject negative amount"""
        with pytest.raises(ValueError):
            Invoice.create(
                vendor="AWS",
                amount=Money("-100", Currency.USD),
                category="Infrastructure",
                description="",
                user_id="admin",
            )


class TestInvoiceApproval:
    """Test invoice approval workflow"""

    def test_approve_pending_invoice(self):
        """Approve a pending invoice"""
        invoice = Invoice.create(
            vendor="AWS",
            amount=Money("1000", Currency.USD),
            category="Infrastructure",
            description="",
            user_id="admin",
        )

        invoice.approve(user_id="manager", approval_level="Manager")

        assert invoice.status == "approved"
        assert invoice.approved_by == "manager"
        assert invoice.approval_level == "Manager"
        assert len(invoice.changes) == 2
        assert invoice.changes[1].event_type == EventType.INVOICE_APPROVED

    def test_cannot_approve_twice(self):
        """Cannot approve already approved invoice"""
        invoice = Invoice.create(
            vendor="AWS",
            amount=Money("1000", Currency.USD),
            category="Infrastructure",
            description="",
            user_id="admin",
        )

        invoice.approve(user_id="manager", approval_level="Manager")

        with pytest.raises(ValueError):
            invoice.approve(user_id="cfo", approval_level="CFO")

    def test_reject_pending_invoice(self):
        """Reject a pending invoice"""
        invoice = Invoice.create(
            vendor="AWS",
            amount=Money("1000", Currency.USD),
            category="Infrastructure",
            description="",
            user_id="admin",
        )

        invoice.reject(user_id="manager", reason="Not approved by finance")

        assert invoice.status == "rejected"
        assert len(invoice.changes) == 2


class TestInvoicePayment:
    """Test invoice payment"""

    def test_pay_approved_invoice(self):
        """Pay an approved invoice"""
        invoice = Invoice.create(
            vendor="AWS",
            amount=Money("1000", Currency.USD),
            category="Infrastructure",
            description="",
            user_id="admin",
        )

        invoice.approve(user_id="manager", approval_level="Manager")
        invoice.mark_paid(user_id="accounting", paid_at=datetime.utcnow())

        assert invoice.status == "paid"
        assert invoice.paid_at is not None

    def test_cannot_pay_pending_invoice(self):
        """Cannot pay pending invoice"""
        invoice = Invoice.create(
            vendor="AWS",
            amount=Money("1000", Currency.USD),
            category="Infrastructure",
            description="",
            user_id="admin",
        )

        with pytest.raises(ValueError):
            invoice.mark_paid(user_id="accounting")


class TestInvoiceQueries:
    """Test invoice query methods"""

    def test_requires_approval(self):
        """Check approval requirement"""
        invoice = Invoice.create(
            vendor="AWS",
            amount=Money("10000", Currency.USD),
            category="Infrastructure",
            description="",
            user_id="admin",
        )

        threshold = Money("5000", Currency.USD)
        assert invoice.requires_approval(threshold)

    def test_is_pending(self):
        """Check pending status"""
        invoice = Invoice.create(
            vendor="AWS",
            amount=Money("1000", Currency.USD),
            category="Infrastructure",
            description="",
            user_id="admin",
        )

        assert invoice.is_pending()
