"""Contains duplicate

Approach:
Walk the list once and keep a set of the numbers seen so far. The first number already in the set is a duplicate.

Complexity:
O(n) time, O(n) space.
"""
from typing import List


class Solution:
    def containsDuplicate(self, nums: List[int]) -> bool:
        seen = set()
        for x in nums:
            if x in seen:
                return True
            seen.add(x)
        return False


if __name__ == "__main__":
    s = Solution()
    assert s.containsDuplicate([1, 2, 3, 1]) is True
    assert s.containsDuplicate([1, 2, 3, 4]) is False
    print("all tests passed")
