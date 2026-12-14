"""Valid anagram

Approach:
Two strings are anagrams when every letter appears the same number of times. Count letters in both with a `Counter` (or a 26-slot array) and compare.

Complexity:
O(n) time, O(1) space for a fixed alphabet.
"""
from collections import Counter


class Solution:
    def isAnagram(self, s: str, t: str) -> bool:
        return len(s) == len(t) and Counter(s) == Counter(t)


if __name__ == "__main__":
    s = Solution()
    assert s.isAnagram("anagram", "nagaram") is True
    assert s.isAnagram("rat", "car") is False
    print("all tests passed")
