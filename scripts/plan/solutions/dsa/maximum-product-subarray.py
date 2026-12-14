"""Maximum product subarray

Approach:
Track both the largest and smallest product ending here, because a negative number turns the smallest into the largest. At each step take max/min of x, x·max, x·min.

Complexity:
O(n) time, O(1) space.
"""
from typing import List


class Solution:
    def maxProduct(self, nums: List[int]) -> int:
        best = hi = lo = nums[0]
        for x in nums[1:]:
            candidates = (x, x * hi, x * lo)
            hi, lo = max(candidates), min(candidates)
            best = max(best, hi)
        return best


if __name__ == "__main__":
    s = Solution()
    assert s.maxProduct([2, 3, -2, 4]) == 6
    assert s.maxProduct([-2, 0, -1]) == 0
    assert s.maxProduct([-2, 3, -4]) == 24
    print("all tests passed")
