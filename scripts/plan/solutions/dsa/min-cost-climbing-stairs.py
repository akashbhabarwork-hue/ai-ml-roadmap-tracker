"""Min cost climbing stairs

Approach:
cost to stand on step i = cost[i] + min(of the two steps below). The top is past the last step, so the answer is the min of the last two.

Complexity:
O(n) time, O(1) space.
"""
from typing import List


class Solution:
    def minCostClimbingStairs(self, cost: List[int]) -> int:
        a, b = 0, 0  # cheapest cost to reach the two previous positions
        for c in cost:
            a, b = b, c + min(a, b)
        return min(a, b)


if __name__ == "__main__":
    s = Solution()
    assert s.minCostClimbingStairs([10, 15, 20]) == 15
    assert s.minCostClimbingStairs([1, 100, 1, 1, 1, 100, 1, 1, 100, 1]) == 6
    print("all tests passed")
