"""Coin change

Approach:
Unbounded knapsack. dp[a] = fewest coins to make amount a = 1 + min(dp[a - coin]) over coins that fit. Unreachable amounts stay at infinity.

Complexity:
O(amount × coins) time, O(amount) space.
"""
from typing import List


class Solution:
    def coinChange(self, coins: List[int], amount: int) -> int:
        inf = amount + 1
        dp = [0] + [inf] * amount
        for a in range(1, amount + 1):
            for c in coins:
                if c <= a and dp[a - c] + 1 < dp[a]:
                    dp[a] = dp[a - c] + 1
        return dp[amount] if dp[amount] < inf else -1


if __name__ == "__main__":
    s = Solution()
    assert s.coinChange([1, 2, 5], 11) == 3
    assert s.coinChange([2], 3) == -1
    assert s.coinChange([1], 0) == 0
    print("all tests passed")
