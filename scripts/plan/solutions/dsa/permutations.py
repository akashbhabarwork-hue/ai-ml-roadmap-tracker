"""Permutations

Approach:
Backtracking: build the permutation one position at a time, choosing any number not used yet. A `used` list keeps the check O(1).

Complexity:
O(n·n!) time, O(n) extra space besides the output.
"""
from typing import List


class Solution:
    def permute(self, nums: List[int]) -> List[List[int]]:
        out, cur, used = [], [], [False] * len(nums)

        def go() -> None:
            if len(cur) == len(nums):
                out.append(cur[:])
                return
            for i, x in enumerate(nums):
                if not used[i]:
                    used[i] = True
                    cur.append(x)
                    go()
                    cur.pop()
                    used[i] = False

        go()
        return out


if __name__ == "__main__":
    assert Solution().permute([1, 2, 3]) == [[1, 2, 3], [1, 3, 2], [2, 1, 3], [2, 3, 1], [3, 1, 2], [3, 2, 1]]
    assert Solution().permute([1]) == [[1]]
    print("all tests passed")
