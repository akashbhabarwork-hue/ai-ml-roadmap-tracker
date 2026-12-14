"""Diameter of binary tree

Approach:
A DFS returns each node's height. The longest path through a node is left height + right height; keep the best of those as you go.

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
    def diameterOfBinaryTree(self, root) -> int:
        best = 0

        def height(node) -> int:
            nonlocal best
            if not node:
                return 0
            left, right = height(node.left), height(node.right)
            best = max(best, left + right)
            return 1 + max(left, right)

        height(root)
        return best


if __name__ == "__main__":
    assert Solution().diameterOfBinaryTree(build([1, 2, 3, 4, 5])) == 3
    assert Solution().diameterOfBinaryTree(build([1, 2])) == 1
    print("all tests passed")
