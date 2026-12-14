"""Daily temperatures

Approach:
Monotonic stack of indices with decreasing temperatures. When a warmer day arrives, pop every colder day from the stack; for each popped day the answer is the distance to today.

Complexity:
O(n) time, O(n) space.
"""
from typing import List


class Solution:
    def dailyTemperatures(self, temperatures: List[int]) -> List[int]:
        out = [0] * len(temperatures)
        stack = []  # indices waiting for a warmer day
        for i, t in enumerate(temperatures):
            while stack and temperatures[stack[-1]] < t:
                j = stack.pop()
                out[j] = i - j
            stack.append(i)
        return out


if __name__ == "__main__":
    s = Solution()
    assert s.dailyTemperatures([73, 74, 75, 71, 69, 72, 76, 73]) == [1, 1, 4, 2, 1, 1, 0, 0]
    assert s.dailyTemperatures([30, 60, 90]) == [1, 1, 0]
    print("all tests passed")
