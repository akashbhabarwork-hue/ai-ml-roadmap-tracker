"""Longest consecutive sequence

Approach:
Put the numbers in a set. Only start counting from numbers that begin a run (`x - 1` not in the set), then walk `x + 1, x + 2, ...`. Each number is visited at most twice, so it's linear without sorting.

Complexity:
O(n) time, O(n) space.
"""
from typing import List


class Solution:
    def longestConsecutive(self, nums: List[int]) -> int:
        values = set(nums)
        best = 0
        for x in values:
            if x - 1 in values:
                continue  # not the start of a run
            length = 1
            while x + length in values:
                length += 1
            best = max(best, length)
        return best


if __name__ == "__main__":
    s = Solution()
    assert s.longestConsecutive([100, 4, 200, 1, 3, 2]) == 4
    assert s.longestConsecutive([0, 3, 7, 2, 5, 8, 4, 6, 0, 1]) == 9
    assert s.longestConsecutive([]) == 0
    print("all tests passed")
