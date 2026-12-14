"""House robber ii

Approach:
The houses form a circle, so the first and last can't both be robbed. Run House Robber twice: once without the last house and once without the first, and take the better.

Complexity:
O(n) time, O(1) space.
"""
from typing import List


class Solution:
    def rob(self, nums: List[int]) -> int:
        def line(houses: List[int]) -> int:
            prev2, prev1 = 0, 0
            for x in houses:
                prev2, prev1 = prev1, max(prev1, prev2 + x)
            return prev1

        if len(nums) == 1:
            return nums[0]
        return max(line(nums[:-1]), line(nums[1:]))


if __name__ == "__main__":
    s = Solution()
    assert s.rob([2, 3, 2]) == 3
    assert s.rob([1, 2, 3, 1]) == 4
    assert s.rob([1, 2, 3]) == 3
    assert s.rob([5]) == 5
    print("all tests passed")
