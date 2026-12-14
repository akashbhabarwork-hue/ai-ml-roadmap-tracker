"""Kth largest element in a stream

Approach:
Keep a min-heap of the k largest values seen. Its smallest value (the top) is the k-th largest. Push each new value and pop when the heap grows past k.

Complexity:
O(log k) per add, O(k) space.
"""
import heapq
from typing import List


class KthLargest:
    def __init__(self, k: int, nums: List[int]):
        self.k = k
        self.heap = []
        for x in nums:
            self.add(x)

    def add(self, val: int) -> int:
        heapq.heappush(self.heap, val)
        if len(self.heap) > self.k:
            heapq.heappop(self.heap)
        return self.heap[0]


if __name__ == "__main__":
    kl = KthLargest(3, [4, 5, 8, 2])
    assert [kl.add(x) for x in (3, 5, 10, 9, 4)] == [4, 5, 5, 8, 8]
    print("all tests passed")
