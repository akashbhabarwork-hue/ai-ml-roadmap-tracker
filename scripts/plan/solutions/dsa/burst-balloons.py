"""Burst balloons

Approach:
Interval DP. Pad with 1 on both ends. dp[l][r] = best coins from bursting everything strictly between l and r. Choose k as the LAST balloon burst there: its neighbours are then l and r, giving nums[l]·nums[k]·nums[r] + dp[l][k] + dp[k][r].

Complexity:
O(n³) time, O(n²) space.
"""
from typing import List


class Solution:
    def maxCoins(self, nums: List[int]) -> int:
        vals = [1] + nums + [1]
        n = len(vals)
        dp = [[0] * n for _ in range(n)]
        for width in range(2, n):
            for l in range(n - width):
                r = l + width
                dp[l][r] = max(vals[l] * vals[k] * vals[r] + dp[l][k] + dp[k][r] for k in range(l + 1, r))
        return dp[0][n - 1]


if __name__ == "__main__":
    s = Solution()
    assert s.maxCoins([3, 1, 5, 8]) == 167
    assert s.maxCoins([1, 5]) == 10
    print("all tests passed")
