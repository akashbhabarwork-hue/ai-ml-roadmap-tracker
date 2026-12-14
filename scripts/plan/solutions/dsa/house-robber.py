"""House robber

Approach:
At each house: rob it (best up to two houses back + this) or skip it (best up to the previous house). Two variables are enough.

Complexity:
O(n) time, O(1) space.
"""
from typing import List


class Solution:
    def rob(self, nums: List[int]) -> int:
        prev2, prev1 = 0, 0
        for x in nums:
            prev2, prev1 = prev1, max(prev1, prev2 + x)
        return prev1


if __name__ == "__main__":
    s = Solution()
    assert s.rob([1, 2, 3, 1]) == 4
    assert s.rob([2, 7, 9, 3, 1]) == 12
    print("all tests passed")
