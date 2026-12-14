"""Network delay time

Approach:
Dijkstra from node k with a min-heap of `(time, node)`. The answer is the largest shortest time, or -1 if some node is never reached.

Complexity:
O(E log V) time, O(V + E) space.
"""
import heapq
from collections import defaultdict
from typing import List


class Solution:
    def networkDelayTime(self, times: List[List[int]], n: int, k: int) -> int:
        graph = defaultdict(list)
        for u, v, w in times:
            graph[u].append((v, w))
        dist = {}
        heap = [(0, k)]
        while heap:
            t, u = heapq.heappop(heap)
            if u in dist:
                continue
            dist[u] = t
            for v, w in graph[u]:
                if v not in dist:
                    heapq.heappush(heap, (t + w, v))
        return max(dist.values()) if len(dist) == n else -1


if __name__ == "__main__":
    s = Solution()
    assert s.networkDelayTime([[2, 1, 1], [2, 3, 1], [3, 4, 1]], 4, 2) == 2
    assert s.networkDelayTime([[1, 2, 1]], 2, 2) == -1
    print("all tests passed")
