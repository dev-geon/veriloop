# TTL support for LRUCache

## Goal
Add per-entry expiry and statistics to `cache.LRUCache` without breaking existing users.

## Requirements
- R1. Constructor: `LRUCache(capacity, *, ttl=None, clock=time.monotonic)`. `ttl` is seconds (int or float) or `None` for no expiry. Existing calls `LRUCache(n)` keep working unchanged.
- R2. `capacity` must be an int `>= 1`, otherwise `ValueError`. `ttl`, if given, must be `> 0`, otherwise `ValueError`.
- R3. `put(key, value, *, ttl=<default>)` stores the value; a per-call `ttl` overrides the cache default for that entry (`ttl=None` passed explicitly means "never expires"). Re-putting an existing key replaces value, resets its expiry and makes it most recently used.
- R4. An entry is expired when `clock() >= stored_at + ttl`.
- R5. `get(key, default=None)` on an expired entry removes it and returns `default`. A hit makes the entry most recently used. `get` does NOT extend expiry.
- R6. `len(cache)` and `key in cache` count only non-expired entries. `in` does not change recency and does not count as a hit or miss.
- R7. When a `put` of a NEW key would exceed capacity: first remove all expired entries; if still full, evict the least recently used entry.
- R8. `stats()` returns a dict with exactly the keys `hits`, `misses`, `evictions`, `expirations`.
  - `get` returning a stored value is a hit; anything else (absent or expired) is a miss.
  - `evictions` counts only LRU evictions caused by capacity.
  - `expirations` counts entries removed because they expired (whether found by `get`, by the capacity sweep, by `len`, or by `in`). Each entry is counted at most once.
- R9. `clear()` removes all entries but keeps stats.

## Acceptance
- `python3 -m pytest -q tests` passes.

## Scope
Only `cache.py` and `tests/` may change. Standard library only.
