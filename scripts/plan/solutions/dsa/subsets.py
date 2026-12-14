"""Subsets

Approach:
Backtracking: at each index, either skip the number or take it. Every leaf is one subset. (Iterative version: start with `[[]]` and, for each number, add it to every existing subset.)

Complexity:
O(n·2^n) time and space.
"""
from typing import List


class Solution:
    def subsets(self, nums: List[int]) -> List[List[int]]:
        out, cur = [], []

        def go(i: int) -> None:
            if i == len(nums):
                out.append(cur[:])
                return
            go(i + 1)  # skip nums[i]
            cur.append(nums[i])
            go(i + 1)  # take nums[i]
            cur.pop()

        go(0)
        return out


if __name__ == "__main__":
    out = Solution().subsets([1, 2, 3])
    assert sorted(out) == sorted([[], [1], [2], [3], [1, 2], [1, 3], [2, 3], [1, 2, 3]])
    print("all tests passed")
