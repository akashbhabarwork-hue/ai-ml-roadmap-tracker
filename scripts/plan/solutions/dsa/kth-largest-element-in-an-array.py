"""Kth largest element in an array

Approach:
A min-heap of size k gives O(n log k): the top is the k-th largest. (Quickselect averages O(n) and is the follow-up to mention.)

Complexity:
O(n log k) time, O(k) space.
"""
import heapq
from typing import List


class Solution:
    def findKthLargest(self, nums: List[int], k: int) -> int:
        heap = nums[:k]
        heapq.heapify(heap)
        for x in nums[k:]:
            if x > heap[0]:
                heapq.heapreplace(heap, x)
        return heap[0]


if __name__ == "__main__":
    assert Solution().findKthLargest([3, 2, 1, 5, 6, 4], 2) == 5
    assert Solution().findKthLargest([3, 2, 3, 1, 2, 4, 5, 5, 6], 4) == 4
    print("all tests passed")
