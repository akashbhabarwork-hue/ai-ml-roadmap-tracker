"""Combination sum ii

Approach:
Like Combination Sum, but each number is used once (recurse from `i + 1`) and duplicate values are skipped at the same level after sorting.

Complexity:
O(2^n) time worst case, O(n) recursion depth.
"""
from typing import List


class Solution:
    def combinationSum2(self, candidates: List[int], target: int) -> List[List[int]]:
        candidates.sort()
        out, cur = [], []

        def go(start: int, remaining: int) -> None:
            if remaining == 0:
                out.append(cur[:])
                return
            for i in range(start, len(candidates)):
                if i > start and candidates[i] == candidates[i - 1]:
                    continue
                if candidates[i] > remaining:
                    break
                cur.append(candidates[i])
                go(i + 1, remaining - candidates[i])
                cur.pop()

        go(0, target)
        return out


if __name__ == "__main__":
    s = Solution()
    assert s.combinationSum2([10, 1, 2, 7, 6, 1, 5], 8) == [[1, 1, 6], [1, 2, 5], [1, 7], [2, 6]]
    assert s.combinationSum2([2, 5, 2, 1, 2], 5) == [[1, 2, 2], [5]]
    print("all tests passed")
