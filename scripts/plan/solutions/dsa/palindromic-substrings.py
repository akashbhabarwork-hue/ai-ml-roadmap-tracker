"""Palindromic substrings

Approach:
Same centre expansion as Longest Palindromic Substring, but count every successful expansion step: each one is a new palindrome.

Complexity:
O(n²) time, O(1) space.
"""
class Solution:
    def countSubstrings(self, s: str) -> int:
        count = 0
        for centre in range(2 * len(s) - 1):
            lo, hi = centre // 2, (centre + 1) // 2
            while lo >= 0 and hi < len(s) and s[lo] == s[hi]:
                count += 1
                lo -= 1
                hi += 1
        return count


if __name__ == "__main__":
    s = Solution()
    assert s.countSubstrings("abc") == 3
    assert s.countSubstrings("aaa") == 6
    print("all tests passed")
