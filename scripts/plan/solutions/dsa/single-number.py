"""Single number

Approach:
XOR everything: pairs cancel (a ^ a = 0) and the single number is left.

Complexity:
O(n) time, O(1) space.
"""
from functools import reduce
from operator import xor
from typing import List


class Solution:
    def singleNumber(self, nums: List[int]) -> int:
        return reduce(xor, nums)


if __name__ == "__main__":
    s = Solution()
    assert s.singleNumber([2, 2, 1]) == 1
    assert s.singleNumber([4, 1, 2, 1, 2]) == 4
    print("all tests passed")
