"""Largest rectangle in histogram

Approach:
Keep a stack of (start index, height) with increasing heights. When a shorter bar arrives, pop taller bars: each popped bar's rectangle ends here, and the new bar can extend back to the earliest popped start. Flush the stack at the end with width up to n.

Complexity:
O(n) time, O(n) space.
"""
from typing import List


class Solution:
    def largestRectangleArea(self, heights: List[int]) -> int:
        stack = []  # (start index, height), heights increasing
        best = 0
        for i, h in enumerate(heights):
            start = i
            while stack and stack[-1][1] > h:
                j, hj = stack.pop()
                best = max(best, hj * (i - j))
                start = j
            stack.append((start, h))
        n = len(heights)
        for j, hj in stack:
            best = max(best, hj * (n - j))
        return best


if __name__ == "__main__":
    s = Solution()
    assert s.largestRectangleArea([2, 1, 5, 6, 2, 3]) == 10
    assert s.largestRectangleArea([2, 4]) == 4
    print("all tests passed")
