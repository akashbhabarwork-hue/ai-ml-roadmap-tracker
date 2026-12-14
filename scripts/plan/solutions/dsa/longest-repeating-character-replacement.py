"""Longest repeating character replacement

Approach:
A window is valid if `window length - count of its most common letter <= k` (that many replacements make it uniform). Grow the window to the right; when it becomes invalid, shrink from the left by one. `max_count` never needs to decrease, because only a larger count can give a longer answer.

Complexity:
O(n) time, O(26) space.
"""
from collections import defaultdict


class Solution:
    def characterReplacement(self, s: str, k: int) -> int:
        counts = defaultdict(int)
        left = max_count = best = 0
        for right, ch in enumerate(s):
            counts[ch] += 1
            max_count = max(max_count, counts[ch])
            while (right - left + 1) - max_count > k:
                counts[s[left]] -= 1
                left += 1
            best = max(best, right - left + 1)
        return best


if __name__ == "__main__":
    s = Solution()
    assert s.characterReplacement("ABAB", 2) == 4
    assert s.characterReplacement("AABABBA", 1) == 4
    print("all tests passed")
