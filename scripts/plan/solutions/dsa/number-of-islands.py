"""Number of islands

Approach:
Scan the grid. Each time you find land that hasn't been visited, that's a new island: flood-fill it (BFS or DFS) to mark all its cells as water.

Complexity:
O(m·n) time, O(m·n) space in the worst case for the queue.
"""
from collections import deque
from typing import List


class Solution:
    def numIslands(self, grid: List[List[str]]) -> int:
        rows, cols = len(grid), len(grid[0])
        islands = 0
        for r in range(rows):
            for c in range(cols):
                if grid[r][c] != "1":
                    continue
                islands += 1
                grid[r][c] = "0"
                q = deque([(r, c)])
                while q:
                    i, j = q.popleft()
                    for ni, nj in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                        if 0 <= ni < rows and 0 <= nj < cols and grid[ni][nj] == "1":
                            grid[ni][nj] = "0"
                            q.append((ni, nj))
        return islands


if __name__ == "__main__":
    g = [list("11000"), list("11000"), list("00100"), list("00011")]
    assert Solution().numIslands(g) == 3
    print("all tests passed")
