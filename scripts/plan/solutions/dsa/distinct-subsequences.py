"""Distinct subsequences

Approach:
dp[j] = ways to form t[:j] from the part of s seen so far. For each character of s, walk j backwards and add dp[j-1] where the characters match (backwards so each s character is used once per count).

Complexity:
O(m·n) time, O(n) space.
"""
class Solution:
    def numDistinct(self, s: str, t: str) -> int:
        dp = [1] + [0] * len(t)
        for ch in s:
            for j in range(len(t), 0, -1):
                if t[j - 1] == ch:
                    dp[j] += dp[j - 1]
        return dp[-1]


if __name__ == "__main__":
    s = Solution()
    assert s.numDistinct("rabbbit", "rabbit") == 3
    assert s.numDistinct("babgbag", "bag") == 5
    print("all tests passed")
