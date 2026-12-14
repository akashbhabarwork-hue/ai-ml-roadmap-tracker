"""Reconstruct itinerary

Approach:
Hierholzer's algorithm for an Eulerian path. Sort each airport's destinations, then DFS taking the smallest remaining ticket; append an airport to the route when it has no tickets left, and reverse at the end.

Complexity:
O(E log E) time, O(E) space.
"""
from collections import defaultdict
from typing import List


class Solution:
    def findItinerary(self, tickets: List[List[str]]) -> List[str]:
        graph = defaultdict(list)
        for src, dst in sorted(tickets, reverse=True):
            graph[src].append(dst)  # reversed so pop() gives the smallest
        route, stack = [], ["JFK"]
        while stack:
            while graph[stack[-1]]:
                stack.append(graph[stack[-1]].pop())
            route.append(stack.pop())
        return route[::-1]


if __name__ == "__main__":
    t = [["MUC", "LHR"], ["JFK", "MUC"], ["SFO", "SJC"], ["LHR", "SFO"]]
    assert Solution().findItinerary(t) == ["JFK", "MUC", "LHR", "SFO", "SJC"]
    t = [["JFK", "SFO"], ["JFK", "ATL"], ["SFO", "ATL"], ["ATL", "JFK"], ["ATL", "SFO"]]
    assert Solution().findItinerary(t) == ["JFK", "ATL", "JFK", "SFO", "ATL", "SFO"]
    print("all tests passed")
