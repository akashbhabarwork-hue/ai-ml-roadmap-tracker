"""Regular expression matching

Approach:
Memoised recursion on (i, j). If the next pattern char is followed by '*', either skip "x*" (j + 2) or, when the current char matches, consume one character of s and stay at j. Otherwise the current chars must match and both advance.

Complexity:
O(m·n) time and space.
"""
from functools import lru_cache


class Solution:
    def isMatch(self, s: str, p: str) -> bool:
        @lru_cache(maxsize=None)
        def match(i: int, j: int) -> bool:
            if j == len(p):
                return i == len(s)
            first = i < len(s) and p[j] in (s[i], ".")
            if j + 1 < len(p) and p[j + 1] == "*":
                return match(i, j + 2) or (first and match(i + 1, j))
            return first and match(i + 1, j + 1)

        return match(0, 0)


if __name__ == "__main__":
    s = Solution()
    assert s.isMatch("aa", "a") is False
    assert s.isMatch("aa", "a*") is True
    assert s.isMatch("ab", ".*") is True
    assert s.isMatch("aab", "c*a*b") is True
    assert s.isMatch("mississippi", "mis*is*p*.") is False
    print("all tests passed")
