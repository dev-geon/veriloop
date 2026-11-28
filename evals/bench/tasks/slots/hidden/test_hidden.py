import sys, os, time, random
sys.path.insert(0, os.environ["REPO"])
from datetime import datetime, timedelta, timezone
import pytest
from calendar_util import free_slots, overlaps

UTC = timezone.utc
KST = timezone(timedelta(hours=9))
M = timedelta(minutes=1)
def t(h, m=0, tz=UTC):
    return datetime(2026, 1, 1, h, m, tzinfo=tz)

def test_unsorted_overlapping_touching():
    b = [(t(13), t(14)), (t(10), t(11)), (t(10, 30), t(12)), (t(12), t(13))]
    assert free_slots(b, t(9), t(17), M) == [(t(9), t(10)), (t(14), t(17))]

def test_clip_and_ignore():
    b = [(t(7), t(10)), (t(16), t(19)), (t(1), t(2)), (t(18), t(20))]
    assert free_slots(b, t(9), t(17), M) == [(t(10), t(16))]

def test_booking_ending_at_day_start_ignored():
    assert free_slots([(t(8), t(9))], t(9), t(10), M) == [(t(9), t(10))]

def test_empty_bookings_full_day():
    assert free_slots([], t(9), t(10), M) == [(t(9), t(10))]

def test_generator_input():
    assert free_slots(iter([(t(9), t(10))]), t(9), t(11), M) == [(t(10), t(11))]

def test_bad_booking():
    with pytest.raises(ValueError):
        free_slots([(t(10), t(10))], t(9), t(12), M)
    with pytest.raises(ValueError):
        free_slots([(t(11), t(10))], t(9), t(12), M)

def test_min_length_inclusive():
    b = [(t(9, 30), t(10))]
    assert free_slots(b, t(9), t(10, 29), timedelta(minutes=30)) == [(t(9), t(9, 30))]

def test_naive_rejected():
    naive = datetime(2026, 1, 1, 10)
    with pytest.raises(ValueError):
        free_slots([(naive, naive + M)], t(9), t(12), M)
    with pytest.raises(ValueError):
        free_slots([], naive, t(12), M)
    with pytest.raises(ValueError):
        free_slots([], t(9), datetime(2026, 1, 1, 12), M)

def test_mixed_timezones():
    # 19:00 KST == 10:00 UTC
    b = [(t(19, tz=KST), t(20, tz=KST))]
    got = free_slots(b, t(9), t(12), M)
    assert got == [(t(9), t(10)), (t(11), t(12))]
    assert all(s.utcoffset() == timedelta(0) and e.utcoffset() == timedelta(0) for s, e in got)

def test_result_tz_is_day_start_tz():
    got = free_slots([], t(18, tz=KST), t(12), M)
    assert got[0][0].utcoffset() == timedelta(hours=9)
    assert got[0][1].utcoffset() == timedelta(hours=9)

def test_bad_day():
    with pytest.raises(ValueError):
        free_slots([], t(10), t(10), M)

def test_not_mutated():
    b = [(t(13), t(14)), (t(10), t(11))]
    snap = list(b)
    free_slots(b, t(9), t(17), M)
    assert b == snap

def test_perf():
    rnd = random.Random(1)
    day0 = t(0)
    b = []
    for _ in range(200_000):
        s = day0 + timedelta(seconds=rnd.randrange(0, 86_000 * 3))
        b.append((s, s + timedelta(seconds=rnd.randrange(1, 5))))
    start = time.perf_counter()
    free_slots(b, day0, day0 + timedelta(days=3), timedelta(seconds=1))
    assert time.perf_counter() - start < 2

def test_overlaps_unchanged():
    assert overlaps(t(9), t(10), t(9, 30), t(11))
    assert not overlaps(t(9), t(10), t(10), t(11))
