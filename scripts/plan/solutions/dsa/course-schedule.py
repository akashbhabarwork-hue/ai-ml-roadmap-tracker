"""Course schedule

Approach:
The courses can all be taken if the prerequisite graph has no cycle. Kahn's algorithm: repeatedly take courses with no remaining prerequisites; if you take all of them, there's no cycle.

Complexity:
O(V + E) time and space.
"""
from collections import deque
from typing import List


class Solution:
    def canFinish(self, numCourses: int, prerequisites: List[List[int]]) -> bool:
        after = [[] for _ in range(numCourses)]
        indegree = [0] * numCourses
        for course, pre in prerequisites:
            after[pre].append(course)
            indegree[course] += 1
        q = deque(i for i in range(numCourses) if indegree[i] == 0)
        taken = 0
        while q:
            c = q.popleft()
            taken += 1
            for nxt in after[c]:
                indegree[nxt] -= 1
                if indegree[nxt] == 0:
                    q.append(nxt)
        return taken == numCourses


if __name__ == "__main__":
    assert Solution().canFinish(2, [[1, 0]]) is True
    assert Solution().canFinish(2, [[1, 0], [0, 1]]) is False
    print("all tests passed")
