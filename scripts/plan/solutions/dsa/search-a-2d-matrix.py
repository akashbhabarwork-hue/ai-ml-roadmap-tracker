"""Search a 2d matrix

Approach:
Rows are sorted and each row starts after the previous one ends, so the matrix is one sorted list of m·n values. Binary search on index k and read it as `matrix[k // n][k % n]`.

Complexity:
O(log(m·n)) time, O(1) space.
"""
from typing import List


class Solution:
    def searchMatrix(self, matrix: List[List[int]], target: int) -> bool:
        m, n = len(matrix), len(matrix[0])
        lo, hi = 0, m * n - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            v = matrix[mid // n][mid % n]
            if v == target:
                return True
            if v < target:
                lo = mid + 1
            else:
                hi = mid - 1
        return False


if __name__ == "__main__":
    grid = [[1, 3, 5, 7], [10, 11, 16, 20], [23, 30, 34, 60]]
    assert Solution().searchMatrix(grid, 3) is True
    assert Solution().searchMatrix(grid, 13) is False
    print("all tests passed")
