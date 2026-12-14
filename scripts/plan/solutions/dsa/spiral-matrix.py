"""Spiral matrix

Approach:
Keep four borders (top, bottom, left, right). Walk the top row, right column, bottom row and left column, shrinking each border after use, until they cross.

Complexity:
O(m·n) time, O(1) extra space.
"""
from typing import List


class Solution:
    def spiralOrder(self, matrix: List[List[int]]) -> List[int]:
        out = []
        top, bottom, left, right = 0, len(matrix) - 1, 0, len(matrix[0]) - 1
        while top <= bottom and left <= right:
            out += matrix[top][left:right + 1]
            top += 1
            out += [matrix[r][right] for r in range(top, bottom + 1)]
            right -= 1
            if top <= bottom:
                out += matrix[bottom][left:right + 1][::-1]
                bottom -= 1
            if left <= right:
                out += [matrix[r][left] for r in range(bottom, top - 1, -1)]
                left += 1
        return out


if __name__ == "__main__":
    s = Solution()
    assert s.spiralOrder([[1, 2, 3], [4, 5, 6], [7, 8, 9]]) == [1, 2, 3, 6, 9, 8, 7, 4, 5]
    assert s.spiralOrder([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]) == [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]
    print("all tests passed")
