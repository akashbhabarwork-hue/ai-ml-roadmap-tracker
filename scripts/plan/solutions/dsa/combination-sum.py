"""Combination sum

Approach:
Backtracking with a start index so combinations aren't repeated in another order. A candidate can be reused, so recurse from the same index after taking it. Sorting lets you stop early once a candidate is too big.

Complexity:
Exponential time, roughly O(n^(target / min)); O(target / min) recursion depth.
"""
from typing import List


class Solution:
    def combinationSum(self, candidates: List[int], target: int) -> List[List[int]]:
        candidates.sort()
        out, cur = [], []

        def go(start: int, remaining: int) -> None:
            if remaining == 0:
                out.append(cur[:])
                return
            for i in range(start, len(candidates)):
                c = candidates[i]
                if c > remaining:
                    break
                cur.append(c)
                go(i, remaining - c)  # same i: reuse allowed
                cur.pop()

        go(0, target)
        return out


if __name__ == "__main__":
    s = Solution()
    assert s.combinationSum([2, 3, 6, 7], 7) == [[2, 2, 3], [7]]
    assert s.combinationSum([2, 3, 5], 8) == [[2, 2, 2, 2], [2, 3, 3], [3, 5]]
    assert s.combinationSum([2], 1) == []
    print("all tests passed")
