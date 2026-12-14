"""Best time to buy and sell stock

Approach:
Keep the lowest price seen so far. Selling today earns `price - lowest`; track the best of those in one pass.

Complexity:
O(n) time, O(1) space.
"""
from typing import List


class Solution:
    def maxProfit(self, prices: List[int]) -> int:
        lowest = float("inf")
        best = 0
        for p in prices:
            lowest = min(lowest, p)
            best = max(best, p - lowest)
        return best


if __name__ == "__main__":
    s = Solution()
    assert s.maxProfit([7, 1, 5, 3, 6, 4]) == 5
    assert s.maxProfit([7, 6, 4, 3, 1]) == 0
    print("all tests passed")
