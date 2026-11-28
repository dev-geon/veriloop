"""In-memory account ledger."""
from decimal import Decimal

_balances: dict[str, Decimal] = {}


def open_account(account: str, initial: Decimal = Decimal("0")) -> None:
    _balances[account] = Decimal(initial)


def get_balance(account: str) -> Decimal:
    return _balances[account]


def reset() -> None:
    _balances.clear()
