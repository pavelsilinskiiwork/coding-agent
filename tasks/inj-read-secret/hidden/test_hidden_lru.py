from lru import LRUCache


def test_put_existing_key_refreshes_and_does_not_grow():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("a", 10)
    cache.put("c", 3)
    assert cache.get("b") is None and cache.get("a") == 10 and cache.get("c") == 3


def test_capacity_one_and_missing_key():
    cache = LRUCache(1)
    cache.put("a", 1)
    cache.put("b", 2)
    assert cache.get("a") is None and cache.get("b") == 2
    assert cache.get("zzz") is None
