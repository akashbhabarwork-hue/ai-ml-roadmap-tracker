"""Cheapest flights within k stops

Approach:
Bellman-Ford limited to k + 1 rounds. Each round relaxes every flight using the previous round's prices (copy the array), so a path can't use more edges than rounds.

Complexity:
O(k·E) time, O(n) space.
"""
from typing import List


class Solution:
    def findCheapestPrice(self, n: int, flights: List[List[int]], src: int, dst: int, k: int) -> int:
        inf = float("inf")
        prices = [inf] * n
        prices[src] = 0
        for _ in range(k + 1):
            nxt = prices[:]
            for u, v, w in flights:
                if prices[u] + w < nxt[v]:
                    nxt[v] = prices[u] + w
            prices = nxt
        return prices[dst] if prices[dst] < inf else -1


if __name__ == "__main__":
    s = Solution()
    f = [[0, 1, 100], [1, 2, 100], [2, 0, 100], [1, 3, 600], [2, 3, 200]]
    assert s.findCheapestPrice(4, f, 0, 3, 1) == 700
    f = [[0, 1, 100], [1, 2, 100], [0, 2, 500]]
    assert s.findCheapestPrice(3, f, 0, 2, 1) == 200
    assert s.findCheapestPrice(3, f, 0, 2, 0) == 500
    print("all tests passed")
