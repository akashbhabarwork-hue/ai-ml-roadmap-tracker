"""Non overlapping intervals

Approach:
Classic activity selection: sort by end time and keep each interval that starts at or after the last kept end. Everything else must be removed.

Complexity:
O(n log n) time, O(1) extra space.
"""
from typing import List


class Solution:
    def eraseOverlapIntervals(self, intervals: List[List[int]]) -> int:
        removed, last_end = 0, float("-inf")
        for start, end in sorted(intervals, key=lambda iv: iv[1]):
            if start >= last_end:
                last_end = end
            else:
                removed += 1
        return removed


if __name__ == "__main__":
    s = Solution()
    assert s.eraseOverlapIntervals([[1, 2], [2, 3], [3, 4], [1, 3]]) == 1
    assert s.eraseOverlapIntervals([[1, 2], [1, 2], [1, 2]]) == 2
    assert s.eraseOverlapIntervals([[1, 2], [2, 3]]) == 0
    print("all tests passed")
