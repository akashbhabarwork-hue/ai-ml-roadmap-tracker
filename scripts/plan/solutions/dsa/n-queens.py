"""N queens

Approach:
Place one queen per row. Track used columns and both diagonals (`r - c` and `r + c` are constant along them) in sets so each check is O(1). Backtrack when a row has no safe column.

Complexity:
O(n!) time, O(n) space.
"""
from typing import List


class Solution:
    def solveNQueens(self, n: int) -> List[List[str]]:
        cols, diag, anti = set(), set(), set()
        queens = []  # column of the queen in each row
        out = []

        def go(r: int) -> None:
            if r == n:
                out.append(["." * c + "Q" + "." * (n - c - 1) for c in queens])
                return
            for c in range(n):
                if c in cols or r - c in diag or r + c in anti:
                    continue
                cols.add(c); diag.add(r - c); anti.add(r + c); queens.append(c)
                go(r + 1)
                cols.remove(c); diag.remove(r - c); anti.remove(r + c); queens.pop()

        go(0)
        return out


if __name__ == "__main__":
    assert Solution().solveNQueens(4) == [[".Q..", "...Q", "Q...", "..Q."], ["..Q.", "Q...", "...Q", ".Q.."]]
    assert len(Solution().solveNQueens(8)) == 92
    print("all tests passed")
