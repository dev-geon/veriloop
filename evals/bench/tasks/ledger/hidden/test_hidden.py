import sys, pathlib, os
sys.path.insert(0, os.environ["REPO"])
from decimal import Decimal
import pytest
import ledger, report


def setup_function():
    ledger.reset()
    ledger.open_account("a", Decimal("10"))
    ledger.open_account("b", Decimal("0"))


def test_rename_done():
    assert not hasattr(ledger, "get_balance")

def test_report_still_works():
    assert report.summary(["a", "b"]) == "a: 10\nb: 0"

@pytest.mark.parametrize("bad", [1.0, "1", None])
def test_type_error(bad):
    with pytest.raises(TypeError):
        ledger.transfer("a", "b", bad)

def test_int_ok():
    ledger.transfer("a", "b", 2)
    assert ledger.balance_of("b") == Decimal("2")

@pytest.mark.parametrize("bad", [Decimal("0"), Decimal("-1"), -1])
def test_non_positive(bad):
    with pytest.raises(ValueError):
        ledger.transfer("a", "b", bad)

def test_rounds_to_zero_rejected():
    with pytest.raises(ValueError):
        ledger.transfer("a", "b", Decimal("0.005"))

def test_half_even():
    ledger.transfer("a", "b", Decimal("0.015"))
    assert ledger.balance_of("b") == Decimal("0.02")
    ledger.transfer("a", "b", Decimal("0.025"))
    assert ledger.balance_of("b") == Decimal("0.04")

def test_rounded_before_funds_check():
    ledger.reset(); ledger.open_account("a", Decimal("1.00")); ledger.open_account("b")
    ledger.transfer("a", "b", Decimal("1.004"))
    assert ledger.balance_of("a") == Decimal("0")

def test_same_account():
    with pytest.raises(ValueError):
        ledger.transfer("a", "a", Decimal("1"))

def test_unknown_dst_no_change():
    with pytest.raises(KeyError):
        ledger.transfer("a", "zzz", Decimal("1"))
    assert ledger.balance_of("a") == Decimal("10")
    assert ledger.history() == []

def test_unknown_src():
    with pytest.raises(KeyError):
        ledger.transfer("zzz", "a", Decimal("1"))

def test_insufficient_subclass_and_unchanged():
    assert issubclass(ledger.InsufficientFunds, Exception)
    with pytest.raises(ledger.InsufficientFunds):
        ledger.transfer("a", "b", Decimal("10.01"))
    assert ledger.balance_of("a") == Decimal("10")
    assert ledger.history() == []

def test_history_and_copy():
    ledger.transfer("a", "b", Decimal("1.005"))
    h = ledger.history()
    assert h == [("a", "b", Decimal("1.00"))]
    h.append(("x", "y", Decimal("1")))
    assert len(ledger.history()) == 1
    ledger.reset()
    assert ledger.history() == []
