"""Product of array except self

Approach:
The answer at i is (product of everything left of i) × (product of everything right of i). Fill the output with prefix products in a left-to-right pass, then multiply in suffix products with a right-to-left pass. No division needed.

Complexity:
O(n) time, O(1) extra space besides the output.
"""
from typing import List


class Solution:
    def productExceptSelf(self, nums: List[int]) -> List[int]:
        n = len(nums)
        out = [1] * n
        prefix = 1
        for i in range(n):
            out[i] = prefix
            prefix *= nums[i]
        suffix = 1
        for i in range(n - 1, -1, -1):
            out[i] *= suffix
            suffix *= nums[i]
        return out


if __name__ == "__main__":
    s = Solution()
    assert s.productExceptSelf([1, 2, 3, 4]) == [24, 12, 8, 6]
    assert s.productExceptSelf([-1, 1, 0, -3, 3]) == [0, 0, 9, 0, 0]
    print("all tests passed")
