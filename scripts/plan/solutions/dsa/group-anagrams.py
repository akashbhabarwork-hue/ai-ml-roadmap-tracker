"""Group anagrams

Approach:
Anagrams share the same letter counts. Use a tuple of 26 counts (or the sorted word) as a dict key and append each word to its group.

Complexity:
O(n·k) time with counts (O(n·k log k) with sorting), O(n·k) space, for n words of length up to k.
"""
from collections import defaultdict
from typing import List


class Solution:
    def groupAnagrams(self, strs: List[str]) -> List[List[str]]:
        groups = defaultdict(list)
        for word in strs:
            counts = [0] * 26
            for ch in word:
                counts[ord(ch) - ord("a")] += 1
            groups[tuple(counts)].append(word)
        return list(groups.values())


if __name__ == "__main__":
    out = Solution().groupAnagrams(["eat", "tea", "tan", "ate", "nat", "bat"])
    assert sorted(sorted(g) for g in out) == [["ate", "eat", "tea"], ["bat"], ["nat", "tan"]]
    print("all tests passed")
