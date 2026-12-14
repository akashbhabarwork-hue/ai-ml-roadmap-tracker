"""Longest palindromic substring

Approach:
Expand around every centre: each character (odd length) and each gap between characters (even length). Keep the longest window found.

Complexity:
O(n²) time, O(1) space.
"""
class Solution:
    def longestPalindrome(self, s: str) -> str:
        best = (0, 1)  # [start, end) of the best palindrome

        def expand(lo: int, hi: int) -> None:
            nonlocal best
            while lo >= 0 and hi < len(s) and s[lo] == s[hi]:
                lo -= 1
                hi += 1
            if hi - lo - 1 > best[1] - best[0]:
                best = (lo + 1, hi)

        for i in range(len(s)):
            expand(i, i)
            expand(i, i + 1)
        return s[best[0]:best[1]]


if __name__ == "__main__":
    s = Solution()
    assert s.longestPalindrome("babad") in ("bab", "aba")
    assert s.longestPalindrome("cbbd") == "bb"
    assert s.longestPalindrome("a") == "a"
    print("all tests passed")
