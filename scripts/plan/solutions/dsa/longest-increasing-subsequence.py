"""Longest increasing subsequence

Approach:
Patience sorting: `tails[k]` is the smallest tail of any increasing subsequence of length k+1. For each number, binary-search the first tail >= it and replace it (or append). The length of `tails` is the answer.

Complexity:
O(n log n) time, O(n) space.
"""
from bisect import bisect_left
from typing import List


class Solution:
    def lengthOfLIS(self, nums: List[int]) -> int:
        tails = []
        for x in nums:
            i = bisect_left(tails, x)
            if i == len(tails):
                tails.append(x)
            else:
                tails[i] = x
        return len(tails)


if __name__ == "__main__":
    s = Solution()
    assert s.lengthOfLIS([10, 9, 2, 5, 3, 7, 101, 18]) == 4
    assert s.lengthOfLIS([0, 1, 0, 3, 2, 3]) == 4
    assert s.lengthOfLIS([7, 7, 7, 7]) == 1
    print("all tests passed")
