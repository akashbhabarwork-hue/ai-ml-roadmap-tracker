"""Minimum window substring

Approach:
Count what `t` needs. Expand the right edge; when a character's count in the window reaches what's needed, one more requirement is met. While all requirements are met, record the window and shrink from the left.

Complexity:
O(|s| + |t|) time, O(alphabet) space.
"""
from collections import Counter


class Solution:
    def minWindow(self, s: str, t: str) -> str:
        need = Counter(t)
        missing = len(need)  # distinct characters still short
        window = Counter()
        left = 0
        best = (float("inf"), 0, 0)
        for right, ch in enumerate(s):
            window[ch] += 1
            if ch in need and window[ch] == need[ch]:
                missing -= 1
            while missing == 0:
                if right - left + 1 < best[0]:
                    best = (right - left + 1, left, right + 1)
                out = s[left]
                window[out] -= 1
                if out in need and window[out] < need[out]:
                    missing += 1
                left += 1
        return s[best[1]:best[2]] if best[0] != float("inf") else ""


if __name__ == "__main__":
    s = Solution()
    assert s.minWindow("ADOBECODEBANC", "ABC") == "BANC"
    assert s.minWindow("a", "a") == "a"
    assert s.minWindow("a", "aa") == ""
    print("all tests passed")
