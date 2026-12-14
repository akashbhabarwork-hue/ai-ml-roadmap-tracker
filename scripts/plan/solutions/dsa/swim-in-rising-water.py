"""Swim in rising water

Approach:
The time to reach a cell is the highest elevation on the path. Dijkstra where a path's cost is its maximum, not its sum: always expand the reachable cell with the lowest elevation.

Complexity:
O(n² log n) time, O(n²) space.
"""
import heapq
from typing import List


class Solution:
    def swimInWater(self, grid: List[List[int]]) -> int:
        n = len(grid)
        heap = [(grid[0][0], 0, 0)]
        seen = {(0, 0)}
        while heap:
            t, r, c = heapq.heappop(heap)
            if (r, c) == (n - 1, n - 1):
                return t
            for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= nr < n and 0 <= nc < n and (nr, nc) not in seen:
                    seen.add((nr, nc))
                    heapq.heappush(heap, (max(t, grid[nr][nc]), nr, nc))
        return -1


if __name__ == "__main__":
    assert Solution().swimInWater([[0, 2], [1, 3]]) == 3
    g = [[0, 1, 2, 3, 4], [24, 23, 22, 21, 5], [12, 13, 14, 15, 16], [11, 17, 18, 19, 20], [10, 9, 8, 7, 6]]
    assert Solution().swimInWater(g) == 16
    print("all tests passed")
