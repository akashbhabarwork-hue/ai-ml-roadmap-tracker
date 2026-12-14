"""Insert interval

Approach:
Three phases in one pass: copy intervals that end before the new one, merge every interval that overlaps it, then copy the rest.

Complexity:
O(n) time, O(n) space for the output.
"""
from typing import List


class Solution:
    def insert(self, intervals: List[List[int]], newInterval: List[int]) -> List[List[int]]:
        out, i, n = [], 0, len(intervals)
        start, end = newInterval
        while i < n and intervals[i][1] < start:
            out.append(intervals[i]); i += 1
        while i < n and intervals[i][0] <= end:
            start, end = min(start, intervals[i][0]), max(end, intervals[i][1]); i += 1
        out.append([start, end])
        out.extend(intervals[i:])
        return out


if __name__ == "__main__":
    s = Solution()
    assert s.insert([[1, 3], [6, 9]], [2, 5]) == [[1, 5], [6, 9]]
    assert s.insert([[1, 2], [3, 5], [6, 7], [8, 10], [12, 16]], [4, 8]) == [[1, 2], [3, 10], [12, 16]]
    assert s.insert([], [5, 7]) == [[5, 7]]
    print("all tests passed")
