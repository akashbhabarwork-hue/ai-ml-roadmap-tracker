"""Lru cache

Approach:
A dict gives O(1) lookup and a doubly linked list keeps recency order. In Python, `OrderedDict` is exactly that: `move_to_end` on every access and `popitem(last=False)` to evict the least recently used key. (In an interview, be ready to build the linked list by hand too.)

Complexity:
O(1) per get and put, O(capacity) space.
"""
from collections import OrderedDict


class LRUCache:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.data = OrderedDict()

    def get(self, key: int) -> int:
        if key not in self.data:
            return -1
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key: int, value: int) -> None:
        if key in self.data:
            self.data.move_to_end(key)
        self.data[key] = value
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)


if __name__ == "__main__":
    c = LRUCache(2)
    c.put(1, 1)
    c.put(2, 2)
    assert c.get(1) == 1
    c.put(3, 3)  # evicts key 2
    assert c.get(2) == -1
    c.put(4, 4)  # evicts key 1
    assert c.get(1) == -1 and c.get(3) == 3 and c.get(4) == 4
    print("all tests passed")
