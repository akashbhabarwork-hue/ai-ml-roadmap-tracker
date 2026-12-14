"""Count good nodes in binary tree

Approach:
DFS carrying the largest value on the path from the root. A node is good if its value is at least that maximum.

Complexity:
O(n) time, O(h) space.
"""
from collections import deque


class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


def build(values):
    """Builds a tree from LeetCode's level-order list, with None for gaps."""
    if not values or values[0] is None:
        return None
    root = TreeNode(values[0])
    q, i = deque([root]), 1
    while q and i < len(values):
        node = q.popleft()
        for side in ("left", "right"):
            if i < len(values) and values[i] is not None:
                child = TreeNode(values[i])
                setattr(node, side, child)
                q.append(child)
            i += 1
    return root


class Solution:
    def goodNodes(self, root) -> int:
        def dfs(node, best) -> int:
            if not node:
                return 0
            good = 1 if node.val >= best else 0
            best = max(best, node.val)
            return good + dfs(node.left, best) + dfs(node.right, best)

        return dfs(root, float("-inf"))


if __name__ == "__main__":
    assert Solution().goodNodes(build([3, 1, 4, 3, None, 1, 5])) == 4
    assert Solution().goodNodes(build([3, 3, None, 4, 2])) == 3
    print("all tests passed")
