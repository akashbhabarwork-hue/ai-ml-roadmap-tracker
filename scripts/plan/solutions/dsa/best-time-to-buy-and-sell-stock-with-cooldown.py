"""Best time to buy and sell stock with cooldown

Approach:
State machine with three states per day: holding a share, just sold (cooldown next), or resting with no share. Update all three from yesterday's values.

Complexity:
O(n) time, O(1) space.
"""
from typing import List


class Solution:
    def maxProfit(self, prices: List[int]) -> int:
        hold, sold, rest = float("-inf"), 0, 0
        for p in prices:
            hold, sold, rest = max(hold, rest - p), hold + p, max(rest, sold)
        return max(sold, rest)


if __name__ == "__main__":
    s = Solution()
    assert s.maxProfit([1, 2, 3, 0, 2]) == 3
    assert s.maxProfit([1]) == 0
    print("all tests passed")
