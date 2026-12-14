"""Koko eating bananas

Approach:
Binary search on the answer. For a speed k the hours needed are `sum(ceil(p / k))`, which only goes down as k grows. Find the smallest k in `[1, max(piles)]` whose hours fit in h.

Complexity:
O(n log max(piles)) time, O(1) space.
"""
from typing import List


class Solution:
    def minEatingSpeed(self, piles: List[int], h: int) -> int:
        lo, hi = 1, max(piles)
        while lo < hi:
            k = (lo + hi) // 2
            hours = sum((p + k - 1) // k for p in piles)
            if hours <= h:
                hi = k
            else:
                lo = k + 1
        return lo


if __name__ == "__main__":
    s = Solution()
    assert s.minEatingSpeed([3, 6, 7, 11], 8) == 4
    assert s.minEatingSpeed([30, 11, 23, 4, 20], 5) == 30
    assert s.minEatingSpeed([30, 11, 23, 4, 20], 6) == 23
    print("all tests passed")
