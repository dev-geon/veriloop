import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from cache import LRUCache


class Clock:
    def __init__(self): self.now = 0.0
    def __call__(self): return self.now


def test_expiry():
    c = Clock()
    cache = LRUCache(2, ttl=10, clock=c)
    cache.put("a", 1)
    c.now = 9.9
    assert cache.get("a") == 1
    c.now = 10
    assert cache.get("a") is None


def test_lru_still_works():
    cache = LRUCache(2)
    cache.put("a", 1); cache.put("b", 2); cache.get("a"); cache.put("c", 3)
    assert cache.get("b") is None
