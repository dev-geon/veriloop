import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from decimal import Decimal
import pytest
import ledger


def setup_function():
    ledger.reset()
    ledger.open_account("a", Decimal("10"))
    ledger.open_account("b", Decimal("0"))


def test_transfer_moves_money():
    ledger.transfer("a", "b", Decimal("3.50"))
    assert ledger.balance_of("a") == Decimal("6.50")
    assert ledger.balance_of("b") == Decimal("3.50")


def test_insufficient():
    with pytest.raises(ledger.InsufficientFunds):
        ledger.transfer("a", "b", Decimal("11"))
