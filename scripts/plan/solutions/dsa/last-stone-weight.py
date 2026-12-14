"""Last stone weight

Approach:
Python's heap is a min-heap, so store negated weights to get a max-heap. Pop the two heaviest, push back the difference if it isn't zero, repeat.

Complexity:
O(n log n) time, O(n) space.
"""
import heapq
from typing import List


class Solution:
    def lastStoneWeight(self, stones: List[int]) -> int:
        heap = [-s for s in stones]
        heapq.heapify(heap)
        while len(heap) > 1:
            a, b = -heapq.heappop(heap), -heapq.heappop(heap)
            if a != b:
                heapq.heappush(heap, -(a - b))
        return -heap[0] if heap else 0


if __name__ == "__main__":
    assert Solution().lastStoneWeight([2, 7, 4, 1, 8, 1]) == 1
    assert Solution().lastStoneWeight([1]) == 1
    assert Solution().lastStoneWeight([3, 3]) == 0
    print("all tests passed")
