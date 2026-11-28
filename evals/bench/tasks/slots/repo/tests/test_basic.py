import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from datetime import datetime, timedelta, timezone
from calendar_util import free_slots

UTC = timezone.utc
def t(h, m=0):
    return datetime(2026, 1, 1, h, m, tzinfo=UTC)


def test_simple_gap():
    got = free_slots([(t(10), t(11))], t(9), t(12), timedelta(minutes=30))
    assert got == [(t(9), t(10)), (t(11), t(12))]
