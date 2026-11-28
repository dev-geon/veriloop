"""Account summary report."""
from ledger import get_balance


def summary(accounts: list[str]) -> str:
    return "\n".join(f"{a}: {get_balance(a)}" for a in accounts)
