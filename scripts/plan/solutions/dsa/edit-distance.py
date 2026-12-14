"""Edit distance

Approach:
dp[i][j] = edits to turn a[:i] into b[:j]. Same characters cost nothing (take the diagonal); otherwise 1 + min(insert, delete, replace). Base cases are i or j deletions/insertions.

Complexity:
O(m·n) time, O(n) space.
"""
class Solution:
    def minDistance(self, word1: str, word2: str) -> int:
        prev = list(range(len(word2) + 1))
        for i, a in enumerate(word1, 1):
            cur = [i]
            for j, b in enumerate(word2, 1):
                if a == b:
                    cur.append(prev[j - 1])
                else:
                    cur.append(1 + min(prev[j], cur[j - 1], prev[j - 1]))
            prev = cur
        return prev[-1]


if __name__ == "__main__":
    s = Solution()
    assert s.minDistance("horse", "ros") == 3
    assert s.minDistance("intention", "execution") == 5
    assert s.minDistance("", "abc") == 3
    print("all tests passed")
