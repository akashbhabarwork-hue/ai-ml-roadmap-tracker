"""Jump game

Approach:
Greedy: track the furthest index you can reach. If you ever stand past it, you're stuck; if it reaches the end, you can finish.

Complexity:
O(n) time, O(1) space.
"""
from typing import List


class Solution:
    def canJump(self, nums: List[int]) -> bool:
        reach = 0
        for i, jump in enumerate(nums):
            if i > reach:
                return False
            reach = max(reach, i + jump)
        return True


if __name__ == "__main__":
    s = Solution()
    assert s.canJump([2, 3, 1, 1, 4]) is True
    assert s.canJump([3, 2, 1, 0, 4]) is False
    print("all tests passed")
