"""Word ladder

Approach:
BFS from the begin word; each level is one more transformation. To find neighbours fast, index words by patterns with one wildcard (`h*t`), so words sharing a pattern differ by one letter.

Complexity:
O(N·L²) time and space for N words of length L.
"""
from collections import defaultdict, deque
from typing import List


class Solution:
    def ladderLength(self, beginWord: str, endWord: str, wordList: List[str]) -> int:
        if endWord not in wordList:
            return 0
        patterns = defaultdict(list)
        for w in wordList + [beginWord]:
            for i in range(len(w)):
                patterns[w[:i] + "*" + w[i + 1:]].append(w)
        seen = {beginWord}
        q = deque([(beginWord, 1)])
        while q:
            word, steps = q.popleft()
            if word == endWord:
                return steps
            for i in range(len(word)):
                for nxt in patterns[word[:i] + "*" + word[i + 1:]]:
                    if nxt not in seen:
                        seen.add(nxt)
                        q.append((nxt, steps + 1))
        return 0


if __name__ == "__main__":
    words = ["hot", "dot", "dog", "lot", "log", "cog"]
    assert Solution().ladderLength("hit", "cog", words) == 5
    assert Solution().ladderLength("hit", "cog", words[:-1]) == 0
    print("all tests passed")
