"""Partition equal subset sum

Approach:
Two equal halves exist if some subset sums to total / 2. 0/1 knapsack over reachable sums; a Python int used as a bitset makes it one shift-and-or per number.

Complexity:
O(n · sum) time, O(sum) bits of space.
"""
from typing import List


class Solution:
    def canPartition(self, nums: List[int]) -> bool:
        total = sum(nums)
        if total % 2:
            return False
        reachable = 1  # bit k set means sum k is reachable
        for x in nums:
            reachable |= reachable << x
        return bool(reachable >> (total // 2) & 1)


if __name__ == "__main__":
    s = Solution()
    assert s.canPartition([1, 5, 11, 5]) is True
    assert s.canPartition([1, 2, 3, 5]) is False
    print("all tests passed")
