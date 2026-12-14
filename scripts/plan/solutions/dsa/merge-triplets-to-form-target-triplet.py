"""Merge triplets to form target triplet

Approach:
Ignore any triplet with a value bigger than the target in some position (merging it would overshoot). From the rest, check that each target value appears in its position in at least one triplet.

Complexity:
O(n) time, O(1) space.
"""
from typing import List


class Solution:
    def mergeTriplets(self, triplets: List[List[int]], target: List[int]) -> bool:
        found = set()
        for t in triplets:
            if all(t[i] <= target[i] for i in range(3)):
                found.update(i for i in range(3) if t[i] == target[i])
        return len(found) == 3


if __name__ == "__main__":
    s = Solution()
    assert s.mergeTriplets([[2, 5, 3], [1, 8, 4], [1, 7, 5]], [2, 7, 5]) is True
    assert s.mergeTriplets([[3, 4, 5], [4, 5, 6]], [3, 2, 5]) is False
    print("all tests passed")
