import sys, os
sys.path.insert(0, os.environ["REPO"])
import pytest
from cache import LRUCache


class Clock:
    def __init__(self): self.now = 0.0
    def __call__(self): return self.now


def mk(cap=2, ttl=None):
    c = Clock()
    return c, LRUCache(cap, ttl=ttl, clock=c)

@pytest.mark.parametrize("cap", [0, -1, 1.5, "2"])
def test_bad_capacity(cap):
    with pytest.raises(ValueError):
        LRUCache(cap)

@pytest.mark.parametrize("ttl", [0, -1])
def test_bad_ttl(ttl):
    with pytest.raises(ValueError):
        LRUCache(1, ttl=ttl)

def test_positional_compat():
    c = LRUCache(1); c.put("a", 1)
    assert c.get("a") == 1

def test_per_call_ttl_and_explicit_none():
    c, cache = mk(3, ttl=5)
    cache.put("short", 1, ttl=1)
    cache.put("forever", 2, ttl=None)
    cache.put("default", 3)
    c.now = 1
    assert cache.get("short") is None
    c.now = 1000
    assert cache.get("forever") == 2
    assert cache.get("default") is None

def test_reput_resets_expiry_and_recency():
    c, cache = mk(2, ttl=10)
    cache.put("a", 1); c.now = 8; cache.put("b", 2); cache.put("a", 9)
    c.now = 15
    assert cache.get("a") == 9
    cache.put("c", 3)  # b expires at 18 so not expired; LRU is b
    assert "b" not in cache and "a" in cache

def test_get_does_not_extend():
    c, cache = mk(2, ttl=10)
    cache.put("a", 1); c.now = 5; cache.get("a"); c.now = 10
    assert cache.get("a") is None

def test_len_and_in_ignore_expired():
    c, cache = mk(3, ttl=10)
    cache.put("a", 1); c.now = 5; cache.put("b", 2); c.now = 10
    assert len(cache) == 1
    assert "a" not in cache and "b" in cache

def test_in_no_recency_no_stats():
    c, cache = mk(2)
    cache.put("a", 1); cache.put("b", 2)
    assert "a" in cache
    cache.put("c", 3)
    assert cache.get("a") is None
    s = cache.stats()
    assert s["hits"] == 0 and s["misses"] == 1

def test_sweep_expired_before_lru():
    c, cache = mk(2)
    cache.put("old", 1, ttl=1)
    cache.put("keep", 2)
    cache.get("old")  # old becomes MRU... but then expires
    c.now = 2
    cache.put("new", 3)
    assert cache.get("keep") == 2 and cache.get("new") == 3
    s = cache.stats()
    assert s["evictions"] == 0 and s["expirations"] == 1

def test_reput_existing_when_full_no_eviction():
    c, cache = mk(2)
    cache.put("a", 1); cache.put("b", 2); cache.put("a", 3)
    assert cache.stats()["evictions"] == 0 and len(cache) == 2

def test_stats_exact_keys_and_counts():
    c, cache = mk(1, ttl=5)
    cache.get("x")            # miss
    cache.put("a", 1)
    cache.get("a")            # hit
    cache.put("b", 2)         # evict a
    c.now = 5
    cache.get("b")            # miss + expiration
    cache.get("b")            # miss, no double count
    assert cache.stats() == {"hits": 1, "misses": 3, "evictions": 1, "expirations": 1}

def test_expiration_counted_once_across_len_and_get():
    c, cache = mk(2, ttl=1)
    cache.put("a", 1); c.now = 1
    len(cache); "a" in cache; cache.get("a"); len(cache)
    assert cache.stats()["expirations"] == 1

def test_clear_keeps_stats():
    c, cache = mk(2)
    cache.put("a", 1); cache.get("a"); cache.clear()
    assert len(cache) == 0 and cache.get("a") is None
    assert cache.stats()["hits"] == 1

def test_float_ttl():
    c, cache = mk(1, ttl=0.5)
    cache.put("a", 1); c.now = 0.49
    assert cache.get("a") == 1
