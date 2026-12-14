"""Surrounded regions

Approach:
An `O` survives only if it connects to the border. Mark every `O` reachable from a border `O` as safe (DFS), then flip all other `O`s to `X` and restore the safe ones.

Complexity:
O(m·n) time and space.
"""
from typing import List


class Solution:
    def solve(self, board: List[List[str]]) -> None:
        rows, cols = len(board), len(board[0])
        stack = [(r, c) for r in range(rows) for c in (0, cols - 1)] + [(r, c) for r in (0, rows - 1) for c in range(cols)]
        while stack:
            r, c = stack.pop()
            if 0 <= r < rows and 0 <= c < cols and board[r][c] == "O":
                board[r][c] = "S"  # safe: touches the border
                stack.extend([(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)])
        for r in range(rows):
            for c in range(cols):
                board[r][c] = "O" if board[r][c] == "S" else "X"


if __name__ == "__main__":
    b = [list("XXXX"), list("XOOX"), list("XXOX"), list("XOXX")]
    Solution().solve(b)
    assert ["".join(r) for r in b] == ["XXXX", "XXXX", "XXXX", "XOXX"]
    print("all tests passed")
