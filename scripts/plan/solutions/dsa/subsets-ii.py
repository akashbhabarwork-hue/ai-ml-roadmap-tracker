"""Subsets ii

Approach:
Sort so duplicates sit together. In the loop over choices at one level, skip a number equal to the previous one at that same level; that removes duplicate subsets without a set.

Complexity:
O(n·2^n) time and space.
"""
from typing import List


class Solution:
    def subsetsWithDup(self, nums: List[int]) -> List[List[int]]:
        nums.sort()
        out, cur = [], []

        def go(start: int) -> None:
            out.append(cur[:])
            for i in range(start, len(nums)):
                if i > start and nums[i] == nums[i - 1]:
                    continue
                cur.append(nums[i])
                go(i + 1)
                cur.pop()

        go(0)
        return out


if __name__ == "__main__":
    assert Solution().subsetsWithDup([1, 2, 2]) == [[], [1], [1, 2], [1, 2, 2], [2], [2, 2]]
    assert Solution().subsetsWithDup([0]) == [[], [0]]
    print("all tests passed")
