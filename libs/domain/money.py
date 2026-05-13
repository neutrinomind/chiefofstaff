"""
Money type - treating currency as first-class citizen

Key principle: Never use floats for financial calculations.
Always use Decimal with this Money type.
"""

from decimal import ROUND_HALF_UP, Decimal
from enum import Enum
from typing import Union


class Currency(str, Enum):
    """Supported currencies - expand as needed"""

    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"
    JPY = "JPY"


class Money:
    """
    Immutable Money type with currency.

    Usage:
        balance = Money(Decimal("100.50"), Currency.USD)
        new_balance = balance + Money(Decimal("50.00"), Currency.USD)
    """

    __slots__ = ("amount", "currency")

    def __init__(self, amount: Union[int, str, Decimal], currency: Currency):
        if isinstance(amount, float):
            raise TypeError(
                "Cannot use float for money. Use Decimal instead: "
                f"Money(Decimal('{amount}'), Currency.USD)"
            )

        amount_decimal = Decimal(str(amount))

        if amount_decimal.as_tuple().exponent < -2:
            raise ValueError(f"Money cannot have more than 2 decimal places, got: {amount}")

        if amount_decimal < 0:
            raise ValueError(f"Money amount cannot be negative: {amount}")

        object.__setattr__(self, "amount", amount_decimal)
        object.__setattr__(self, "currency", currency)

    def __setattr__(self, name: str, value: object) -> None:
        if hasattr(self, name):
            raise AttributeError("Money is immutable")
        object.__setattr__(self, name, value)

    def __add__(self, other: "Money") -> "Money":
        """Add two Money objects"""
        if not isinstance(other, Money):
            return NotImplemented
        if other.currency != self.currency:
            raise ValueError(f"Cannot add {other.currency.value} to {self.currency.value}")
        return Money(self.amount + other.amount, self.currency)

    def __radd__(self, other):
        if other == 0:  # For sum()
            return self
        return self.__add__(other)

    def __sub__(self, other: "Money") -> "Money":
        """Subtract two Money objects"""
        if not isinstance(other, Money):
            return NotImplemented
        if other.currency != self.currency:
            raise ValueError(
                f"Cannot subtract {other.currency.value} from {self.currency.value}"
            )
        result = self.amount - other.amount
        if result < 0:
            pass
        return Money(result, self.currency)

    def __mul__(self, factor: Union[int, Decimal, float]) -> "Money":
        """Multiply Money by a factor"""
        if isinstance(factor, float):
            factor = Decimal(str(factor))
        return Money(self.amount * Decimal(str(factor)), self.currency)

    def __rmul__(self, factor: Union[int, Decimal]) -> "Money":
        """Right multiplication"""
        return self.__mul__(factor)

    def __truediv__(self, divisor: Union[int, Decimal]) -> "Money":
        """Divide Money by a divisor"""
        if divisor == 0:
            raise ValueError("Cannot divide by zero")
        if isinstance(divisor, float):
            divisor = Decimal(str(divisor))
        result = self.amount / Decimal(str(divisor))
        result = result.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return Money(result, self.currency)

    def __eq__(self, other: object) -> bool:
        """Check equality"""
        if not isinstance(other, Money):
            return False
        return self.amount == other.amount and self.currency == other.currency

    def __lt__(self, other: "Money") -> bool:
        """Less than comparison"""
        if not isinstance(other, Money):
            return NotImplemented
        if other.currency != self.currency:
            raise ValueError(f"Cannot compare {self.currency.value} to {other.currency.value}")
        return self.amount < other.amount

    def __le__(self, other: "Money") -> bool:
        """Less than or equal"""
        return self == other or self < other

    def __gt__(self, other: "Money") -> bool:
        """Greater than"""
        if not isinstance(other, Money):
            return NotImplemented
        if other.currency != self.currency:
            raise ValueError(f"Cannot compare {self.currency.value} to {other.currency.value}")
        return self.amount > other.amount

    def __ge__(self, other: "Money") -> bool:
        """Greater than or equal"""
        return self == other or self > other

    def __str__(self) -> str:
        """String representation"""
        return f"{self.currency.value} {self.amount:,.2f}"

    def __repr__(self) -> str:
        """Developer representation"""
        return f"Money(Decimal('{self.amount}'), Currency.{self.currency.name})"

    def __hash__(self) -> int:
        """Make hashable for use in dicts/sets"""
        return hash((self.amount, self.currency))

    def is_zero(self) -> bool:
        """Check if amount is zero"""
        return self.amount == 0

    def is_positive(self) -> bool:
        """Check if amount is positive"""
        return self.amount > 0

    def is_negative(self) -> bool:
        """Check if amount is negative"""
        return self.amount < 0

    def negate(self) -> "Money":
        """Return negated amount"""
        return Money(-self.amount, self.currency)

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization"""
        return {
            "amount": str(self.amount),
            "currency": self.currency.value,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Money":
        """Create from dictionary"""
        return cls(
            amount=Decimal(data["amount"]),
            currency=Currency(data["currency"]),
        )
