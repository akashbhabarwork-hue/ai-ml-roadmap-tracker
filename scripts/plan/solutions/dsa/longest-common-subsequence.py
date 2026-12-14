"""Longest common subsequence

Approach:
dp[i][j] = LCS of a[:i] and b[:j]. Equal characters extend the diagonal by 1; otherwise take the max of dropping one character from either string. One rolling row is enough.

Complexity:
O(m·n) time, O(n) space.
"""
class Solution:
    def longestCommonSubsequence(self, text1: str, text2: str) -> int:
        prev = [0] * (len(text2) + 1)
        for a in text1:
            cur = [0]
            for j, b in enumerate(text2):
                cur.append(prev[j] + 1 if a == b else max(prev[j + 1], cur[j]))
            prev = cur
        return prev[-1]


if __name__ == "__main__":
    s = Solution()
    assert s.longestCommonSubsequence("abcde", "ace") == 3
    assert s.longestCommonSubsequence("abc", "abc") == 3
    assert s.longestCommonSubsequence("abc", "def") == 0
    print("all tests passed")
