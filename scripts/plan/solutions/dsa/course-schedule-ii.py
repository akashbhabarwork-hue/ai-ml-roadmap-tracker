"""Course schedule ii

Approach:
Same topological sort as Course Schedule, but record the order courses are taken. If not every course is taken there's a cycle, so return an empty list.

Complexity:
O(V + E) time and space.
"""
from collections import deque
from typing import List


class Solution:
    def findOrder(self, numCourses: int, prerequisites: List[List[int]]) -> List[int]:
        after = [[] for _ in range(numCourses)]
        indegree = [0] * numCourses
        for course, pre in prerequisites:
            after[pre].append(course)
            indegree[course] += 1
        q = deque(i for i in range(numCourses) if indegree[i] == 0)
        order = []
        while q:
            c = q.popleft()
            order.append(c)
            for nxt in after[c]:
                indegree[nxt] -= 1
                if indegree[nxt] == 0:
                    q.append(nxt)
        return order if len(order) == numCourses else []


if __name__ == "__main__":
    assert Solution().findOrder(2, [[1, 0]]) == [0, 1]
    assert Solution().findOrder(4, [[1, 0], [2, 0], [3, 1], [3, 2]]) == [0, 1, 2, 3]
    assert Solution().findOrder(2, [[0, 1], [1, 0]]) == []
    print("all tests passed")
