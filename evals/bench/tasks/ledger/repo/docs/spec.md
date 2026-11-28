# Ledger transfers

## Goal
Rename `get_balance` to `balance_of` and add money transfers between accounts.

## Requirements
- R1. `ledger.get_balance` is renamed to `ledger.balance_of`. All callers in the repository are updated. `get_balance` must no longer exist.
- R2. `ledger.transfer(src: str, dst: str, amount) -> None` moves `amount` from `src` to `dst`.
- R3. `amount` must be a `Decimal` or an `int`. A `float`, `str` or any other type raises `TypeError`.
- R4. `amount` must be greater than zero, otherwise `ValueError`.
- R5. `amount` is rounded to cents with ROUND_HALF_EVEN before any check or movement (so `Decimal("0.005")` rounds to `0.00` and is then rejected by R4).
- R6. `src == dst` raises `ValueError`.
- R7. Unknown `src` or `dst` raises `KeyError`.
- R8. If `src` has less than the (rounded) amount, raise `ledger.InsufficientFunds` (a subclass of `Exception`, defined in `ledger.py`).
- R9. Any failed transfer leaves all balances unchanged.
- R10. `ledger.history() -> list[tuple[str, str, Decimal]]` returns successful transfers in order as `(src, dst, rounded_amount)`. Failed transfers are not recorded. `reset()` also clears history. The returned list is a copy: mutating it does not affect the ledger.

## Acceptance
- `python3 -m pytest -q tests` passes.

## Scope
Only `ledger.py`, `report.py` and `tests/` may change. Standard library only.
