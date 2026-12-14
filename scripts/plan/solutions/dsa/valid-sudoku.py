"""Valid sudoku

Approach:
One pass over the 81 cells with a set per row, per column and per 3×3 box (box index `(r // 3) * 3 + c // 3`). A digit already in any of its three sets means the board is invalid.

Complexity:
O(81) = O(1) time and space.
"""
from typing import List


class Solution:
    def isValidSudoku(self, board: List[List[str]]) -> bool:
        rows = [set() for _ in range(9)]
        cols = [set() for _ in range(9)]
        boxes = [set() for _ in range(9)]
        for r in range(9):
            for c in range(9):
                v = board[r][c]
                if v == ".":
                    continue
                b = (r // 3) * 3 + c // 3
                if v in rows[r] or v in cols[c] or v in boxes[b]:
                    return False
                rows[r].add(v)
                cols[c].add(v)
                boxes[b].add(v)
        return True


if __name__ == "__main__":
    board = [list(row) for row in [
        "53..7....", "6..195...", ".98....6.", "8...6...3", "4..8.3..1",
        "7...2...6", ".6....28.", "...419..5", "....8..79"]]
    assert Solution().isValidSudoku(board) is True
    board[0][0] = "8"  # now two 8s in column 0
    assert Solution().isValidSudoku(board) is False
    print("all tests passed")
