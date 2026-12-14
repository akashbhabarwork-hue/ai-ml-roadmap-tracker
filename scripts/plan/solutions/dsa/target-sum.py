"""Target sum

Approach:
Map each running sum to how many sign choices reach it. For each number, every sum s spreads to s + x and s - x. (Or reduce to a subset-sum count with target (total + target) / 2.)

Complexity:
O(n · range of sums) time and space.
"""
from collections import Counter
from typing import List


class Solution:
    def findTargetSumWays(self, nums: List[int], target: int) -> int:
        ways = Counter({0: 1})
        for x in nums:
            nxt = Counter()
            for s, count in ways.items():
                nxt[s + x] += count
                nxt[s - x] += count
            ways = nxt
        return ways[target]


if __name__ == "__main__":
    s = Solution()
    assert s.findTargetSumWays([1, 1, 1, 1, 1], 3) == 5
    assert s.findTargetSumWays([1], 1) == 1
    print("all tests passed")
