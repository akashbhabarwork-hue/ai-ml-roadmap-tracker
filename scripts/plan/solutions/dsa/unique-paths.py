"""Unique paths

Approach:
paths(r, c) = paths(r-1, c) + paths(r, c-1). Keep one row and add the left neighbour in place. (Or the closed form C(m+n-2, m-1).)

Complexity:
O(m·n) time, O(n) space.
"""
class Solution:
    def uniquePaths(self, m: int, n: int) -> int:
        row = [1] * n
        for _ in range(1, m):
            for c in range(1, n):
                row[c] += row[c - 1]
        return row[-1]


if __name__ == "__main__":
    s = Solution()
    assert s.uniquePaths(3, 7) == 28
    assert s.uniquePaths(3, 2) == 3
    print("all tests passed")
