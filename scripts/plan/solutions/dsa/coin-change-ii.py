"""Coin change ii

Approach:
Count combinations (order doesn't matter): loop over coins in the outer loop and amounts in the inner loop, so each combination is counted once. dp[a] += dp[a - coin].

Complexity:
O(amount × coins) time, O(amount) space.
"""
from typing import List


class Solution:
    def change(self, amount: int, coins: List[int]) -> int:
        dp = [1] + [0] * amount
        for c in coins:
            for a in range(c, amount + 1):
                dp[a] += dp[a - c]
        return dp[amount]


if __name__ == "__main__":
    s = Solution()
    assert s.change(5, [1, 2, 5]) == 4
    assert s.change(3, [2]) == 0
    assert s.change(10, [10]) == 1
    print("all tests passed")
