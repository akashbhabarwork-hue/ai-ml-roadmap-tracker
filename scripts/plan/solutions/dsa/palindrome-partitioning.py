"""Palindrome partitioning

Approach:
Backtracking over cut positions: from index `start`, try every end where `s[start:end]` is a palindrome, take it, and recurse on the rest.

Complexity:
O(n·2^n) time, O(n) recursion depth.
"""
from typing import List


class Solution:
    def partition(self, s: str) -> List[List[str]]:
        out, cur = [], []

        def go(start: int) -> None:
            if start == len(s):
                out.append(cur[:])
                return
            for end in range(start + 1, len(s) + 1):
                piece = s[start:end]
                if piece == piece[::-1]:
                    cur.append(piece)
                    go(end)
                    cur.pop()

        go(0)
        return out


if __name__ == "__main__":
    assert Solution().partition("aab") == [["a", "a", "b"], ["aa", "b"]]
    assert Solution().partition("a") == [["a"]]
    print("all tests passed")
