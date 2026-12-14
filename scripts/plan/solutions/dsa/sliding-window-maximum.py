"""Sliding window maximum

Approach:
Keep a deque of indices whose values are decreasing. Before adding index i, pop smaller values from the back (they can never be a maximum again). Pop the front when it falls out of the window. The front is always the window's maximum.

Complexity:
O(n) time, O(k) space.
"""
from collections import deque
from typing import List


class Solution:
    def maxSlidingWindow(self, nums: List[int], k: int) -> List[int]:
        q = deque()  # indices, values decreasing
        out = []
        for i, x in enumerate(nums):
            while q and nums[q[-1]] <= x:
                q.pop()
            q.append(i)
            if q[0] <= i - k:
                q.popleft()
            if i >= k - 1:
                out.append(nums[q[0]])
        return out


if __name__ == "__main__":
    s = Solution()
    assert s.maxSlidingWindow([1, 3, -1, -3, 5, 3, 6, 7], 3) == [3, 3, 5, 5, 6, 7]
    assert s.maxSlidingWindow([1], 1) == [1]
    print("all tests passed")
