"""Maximum subarray

Approach:
Kadane's algorithm: the best sum ending here is either this number alone or this number plus the best sum ending at the previous index. Track the overall best.

Complexity:
O(n) time, O(1) space.
"""
from typing import List


class Solution:
    def maxSubArray(self, nums: List[int]) -> int:
        best = cur = nums[0]
        for x in nums[1:]:
            cur = max(x, cur + x)
            best = max(best, cur)
        return best


if __name__ == "__main__":
    s = Solution()
    assert s.maxSubArray([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6
    assert s.maxSubArray([1]) == 1
    assert s.maxSubArray([-3, -1, -2]) == -1
    print("all tests passed")
