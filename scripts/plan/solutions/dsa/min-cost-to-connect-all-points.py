"""Min cost to connect all points

Approach:
Minimum spanning tree on the complete graph with Manhattan distances. Prim's algorithm with an array of best distances (O(n²), no heap) is simplest for a dense graph: repeatedly add the closest point not yet in the tree.

Complexity:
O(n²) time, O(n) space.
"""
from typing import List


class Solution:
    def minCostConnectPoints(self, points: List[List[int]]) -> int:
        n = len(points)
        best = [float("inf")] * n  # cheapest edge from the tree to each point
        in_tree = [False] * n
        best[0] = 0
        total = 0
        for _ in range(n):
            u = min((i for i in range(n) if not in_tree[i]), key=best.__getitem__)
            in_tree[u] = True
            total += best[u]
            ux, uy = points[u]
            for v in range(n):
                if not in_tree[v]:
                    d = abs(ux - points[v][0]) + abs(uy - points[v][1])
                    if d < best[v]:
                        best[v] = d
        return total


if __name__ == "__main__":
    assert Solution().minCostConnectPoints([[0, 0], [2, 2], [3, 10], [5, 2], [7, 0]]) == 20
    assert Solution().minCostConnectPoints([[3, 12], [-2, 5], [-4, 1]]) == 18
    print("all tests passed")
