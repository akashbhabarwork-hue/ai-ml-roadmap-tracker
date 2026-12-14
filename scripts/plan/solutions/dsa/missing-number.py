"""Missing number

Approach:
XOR every index 0..n with every value; matching pairs cancel and the missing number remains. (Or n(n+1)/2 minus the sum.)

Complexity:
O(n) time, O(1) space.
"""
from typing import List


class Solution:
    def missingNumber(self, nums: List[int]) -> int:
        result = len(nums)
        for i, x in enumerate(nums):
            result ^= i ^ x
        return result


if __name__ == "__main__":
    s = Solution()
    assert s.missingNumber([3, 0, 1]) == 2
    assert s.missingNumber([0, 1]) == 2
    assert s.missingNumber([9, 6, 4, 2, 3, 5, 7, 0, 1]) == 8
    print("all tests passed")
