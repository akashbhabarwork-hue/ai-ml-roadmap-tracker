"""Minimum interval to include each query

Approach:
Answer queries in sorted order. Push intervals that start at or before the query into a min-heap keyed by size; pop those that end before the query. The heap top is the smallest interval covering it.

Complexity:
O((n + q) log n) time, O(n + q) space.
"""
import heapq
from typing import List


class Solution:
    def minInterval(self, intervals: List[List[int]], queries: List[int]) -> List[int]:
        intervals.sort()
        heap, answer, i = [], {}, 0
        for q in sorted(set(queries)):
            while i < len(intervals) and intervals[i][0] <= q:
                l, r = intervals[i]
                heapq.heappush(heap, (r - l + 1, r))
                i += 1
            while heap and heap[0][1] < q:
                heapq.heappop(heap)
            answer[q] = heap[0][0] if heap else -1
        return [answer[q] for q in queries]


if __name__ == "__main__":
    s = Solution()
    assert s.minInterval([[1, 4], [2, 4], [3, 6], [4, 4]], [2, 3, 4, 5]) == [3, 3, 1, 4]
    assert s.minInterval([[2, 3], [2, 5], [1, 8], [20, 25]], [2, 19, 5, 22]) == [2, -1, 4, 6]
    print("all tests passed")
