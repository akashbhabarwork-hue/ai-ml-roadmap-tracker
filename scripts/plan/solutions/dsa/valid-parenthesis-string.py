"""Valid parenthesis string

Approach:
Track the range [lo, hi] of possible open-bracket counts. '(' raises both, ')' lowers both, '*' lowers lo and raises hi. If hi goes negative, fail; clamp lo at 0. Valid if lo is 0 at the end.

Complexity:
O(n) time, O(1) space.
"""
class Solution:
    def checkValidString(self, s: str) -> bool:
        lo = hi = 0
        for ch in s:
            if ch == "(":
                lo, hi = lo + 1, hi + 1
            elif ch == ")":
                lo, hi = lo - 1, hi - 1
            else:
                lo, hi = lo - 1, hi + 1
            if hi < 0:
                return False
            lo = max(lo, 0)
        return lo == 0


if __name__ == "__main__":
    s = Solution()
    assert s.checkValidString("()") is True
    assert s.checkValidString("(*)") is True
    assert s.checkValidString("(*))") is True
    assert s.checkValidString(")(") is False
    print("all tests passed")
