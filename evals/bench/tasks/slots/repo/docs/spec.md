# Free slots

## Goal
Add `calendar_util.free_slots` that returns the free gaps in a day given existing bookings.

## Requirements
- R1. Signature: `free_slots(bookings, day_start, day_end, min_length) -> list[tuple[datetime, datetime]]`.
  `bookings` is an iterable of `(start, end)` datetime pairs, `min_length` a `timedelta`.
- R2. Bookings may be unsorted and may overlap or touch each other. Touching bookings (one ends exactly when the next starts) leave no gap between them.
- R3. Bookings partially outside `[day_start, day_end)` are clipped to the day; bookings entirely outside are ignored.
- R4. A booking with `end <= start` raises `ValueError`.
- R5. Return gaps sorted by start, as half-open intervals. Only gaps whose length is `>= min_length` are returned (a gap exactly `min_length` long is included).
- R6. All datetimes must be timezone-aware. Any naive datetime (in bookings, `day_start` or `day_end`) raises `ValueError`. Aware datetimes in different time zones are compared by absolute instant; returned gaps use `day_start`'s time zone.
- R7. `day_end <= day_start` raises `ValueError`.
- R8. The input is not mutated (a list passed in keeps its order and contents).
- R9. Must handle 200,000 bookings in under 2 seconds (O(n log n)).
- R10. The existing `overlaps` function keeps its behavior.

## Acceptance
- `python3 -m pytest -q tests` passes.

## Scope
Only `calendar_util.py` and `tests/` may change. Standard library only.
