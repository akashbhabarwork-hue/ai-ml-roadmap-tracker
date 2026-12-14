"""Max area of island

Approach:
Same flood fill as Number of Islands, but the fill returns how many cells it sank. Keep the largest.

Complexity:
O(m·n) time and space.
"""
from typing import List


class Solution:
    def maxAreaOfIsland(self, grid: List[List[int]]) -> int:
        rows, cols = len(grid), len(grid[0])

        def sink(r: int, c: int) -> int:
            stack, area = [(r, c)], 0
            grid[r][c] = 0
            while stack:
                i, j = stack.pop()
                area += 1
                for ni, nj in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    if 0 <= ni < rows and 0 <= nj < cols and grid[ni][nj] == 1:
                        grid[ni][nj] = 0
                        stack.append((ni, nj))
            return area

        return max((sink(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == 1), default=0)


if __name__ == "__main__":
    g = [[0, 0, 1, 0, 0], [0, 1, 1, 0, 0], [0, 0, 0, 1, 1], [0, 0, 0, 1, 0]]
    assert Solution().maxAreaOfIsland(g) == 3
    assert Solution().maxAreaOfIsland([[0, 0]]) == 0
    print("all tests passed")
