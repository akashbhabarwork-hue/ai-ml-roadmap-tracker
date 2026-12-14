"""Clone graph

Approach:
DFS with a dict from original node to its copy. Create the copy before visiting neighbours, so cycles find the copy already in the dict.

Complexity:
O(V + E) time, O(V) space.
"""
class Node:
    def __init__(self, val=0, neighbors=None):
        self.val = val
        self.neighbors = neighbors if neighbors is not None else []


class Solution:
    def cloneGraph(self, node):
        copies = {}

        def clone(n):
            if n in copies:
                return copies[n]
            c = copies[n] = Node(n.val)
            c.neighbors = [clone(x) for x in n.neighbors]
            return c

        return clone(node) if node else None


if __name__ == "__main__":
    a, b, c, d = Node(1), Node(2), Node(3), Node(4)
    a.neighbors, b.neighbors, c.neighbors, d.neighbors = [b, d], [a, c], [b, d], [a, c]
    ca = Solution().cloneGraph(a)
    assert ca is not a and [n.val for n in ca.neighbors] == [2, 4]
    assert ca.neighbors[0].neighbors[0] is ca  # the cycle points back to the copy
    print("all tests passed")
