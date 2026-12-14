"""Generate parentheses

Approach:
Backtracking: add `(` while fewer than n are open, add `)` while fewer closes than opens. Every finished string of length 2n is valid.

Complexity:
O(4^n / √n) time (the Catalan number of results), O(n) recursion depth.
"""
from typing import List


class Solution:
    def generateParenthesis(self, n: int) -> List[str]:
        out = []

        def go(cur: str, opened: int, closed: int) -> None:
            if len(cur) == 2 * n:
                out.append(cur)
                return
            if opened < n:
                go(cur + "(", opened + 1, closed)
            if closed < opened:
                go(cur + ")", opened, closed + 1)

        go("", 0, 0)
        return out


if __name__ == "__main__":
    s = Solution()
    assert s.generateParenthesis(3) == ["((()))", "(()())", "(())()", "()(())", "()()()"]
    assert s.generateParenthesis(1) == ["()"]
    print("all tests passed")
