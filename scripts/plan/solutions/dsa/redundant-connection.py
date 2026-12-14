"""Redundant connection

Approach:
Union-find. Add edges one by one; the first edge whose two ends already share a root would close a cycle, so it's the redundant one.

Complexity:
O(n·α(n)) time, O(n) space.
"""
from typing import List


class Solution:
    def findRedundantConnection(self, edges: List[List[int]]) -> List[int]:
        parent = list(range(len(edges) + 1))

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]  # path halving
                x = parent[x]
            return x

        for a, b in edges:
            ra, rb = find(a), find(b)
            if ra == rb:
                return [a, b]
            parent[ra] = rb
        return []


if __name__ == "__main__":
    assert Solution().findRedundantConnection([[1, 2], [1, 3], [2, 3]]) == [2, 3]
    assert Solution().findRedundantConnection([[1, 2], [2, 3], [3, 4], [1, 4], [1, 5]]) == [1, 4]
    print("all tests passed")
