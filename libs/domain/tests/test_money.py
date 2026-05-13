"""Tests for Money type"""

from decimal import Decimal

import pytest

from libs.domain.money import Currency, Money


class TestMoneyCreation:
    """Test Money creation and validation"""

    def test_create_valid_money(self):
        """Create valid money"""
        money = Money(Decimal("100.50"), Currency.USD)
        assert money.amount == Decimal("100.50")
        assert money.currency == Currency.USD

    def test_create_with_string_amount(self):
        """Create money from string"""
        money = Money("100.50", Currency.USD)
        assert money.amount == Decimal("100.50")

    def test_reject_float_amount(self):
        """Cannot use float"""
        with pytest.raises(TypeError):
            Money(100.50, Currency.USD)

    def test_reject_negative_amount(self):
        """Cannot create negative money"""
        with pytest.raises(ValueError):
            Money("-100", Currency.USD)

    def test_reject_too_many_decimals(self):
        """Cannot have more than 2 decimal places"""
        with pytest.raises(ValueError):
            Money("100.999", Currency.USD)


class TestMoneyArithmetic:
    """Test Money arithmetic operations"""

    def test_add_same_currency(self):
        """Add two Money objects"""
        m1 = Money("100", Currency.USD)
        m2 = Money("50", Currency.USD)
        result = m1 + m2
        assert result.amount == Decimal("150")

    def test_add_different_currency_fails(self):
        """Cannot add different currencies"""
        m1 = Money("100", Currency.USD)
        m2 = Money("50", Currency.EUR)
        with pytest.raises(ValueError):
            m1 + m2

    def test_subtract(self):
        """Subtract Money"""
        m1 = Money("100", Currency.USD)
        m2 = Money("30", Currency.USD)
        result = m1 - m2
        assert result.amount == Decimal("70")

    def test_multiply(self):
        """Multiply Money"""
        m = Money("100", Currency.USD)
        result = m * 2
        assert result.amount == Decimal("200")

    def test_divide(self):
        """Divide Money"""
        m = Money("100", Currency.USD)
        result = m / 2
        assert result.amount == Decimal("50.00")


class TestMoneyComparison:
    """Test Money comparison operations"""

    def test_equal(self):
        """Test equality"""
        m1 = Money("100", Currency.USD)
        m2 = Money("100", Currency.USD)
        assert m1 == m2

    def test_less_than(self):
        """Test less than"""
        m1 = Money("50", Currency.USD)
        m2 = Money("100", Currency.USD)
        assert m1 < m2

    def test_greater_than(self):
        """Test greater than"""
        m1 = Money("100", Currency.USD)
        m2 = Money("50", Currency.USD)
        assert m1 > m2


class TestMoneyUtilities:
    """Test Money utility methods"""

    def test_is_zero(self):
        """Check if zero"""
        m = Money("0", Currency.USD)
        assert m.is_zero()

    def test_is_positive(self):
        """Check if positive"""
        m = Money("100", Currency.USD)
        assert m.is_positive()

    def test_string_representation(self):
        """Test string representation"""
        m = Money("100.50", Currency.USD)
        assert str(m) == "USD 100.50"
