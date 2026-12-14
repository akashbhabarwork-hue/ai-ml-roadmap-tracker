"""K closest points to origin

Approach:
Keep a max-heap of size k on squared distance (store negatives). Any point closer than the farthest kept point replaces it. No square roots needed.

Complexity:
O(n log k) time, O(k) space.
"""
import heapq
from typing import List


class Solution:
    def kClosest(self, points: List[List[int]], k: int) -> List[List[int]]:
        heap = []  # (-distance², x, y)
        for x, y in points:
            d = x * x + y * y
            if len(heap) < k:
                heapq.heappush(heap, (-d, x, y))
            elif -heap[0][0] > d:
                heapq.heapreplace(heap, (-d, x, y))
        return [[x, y] for _, x, y in heap]


if __name__ == "__main__":
    assert Solution().kClosest([[1, 3], [-2, 2]], 1) == [[-2, 2]]
    assert sorted(Solution().kClosest([[3, 3], [5, -1], [-2, 4]], 2)) == [[-2, 4], [3, 3]]
    print("all tests passed")
