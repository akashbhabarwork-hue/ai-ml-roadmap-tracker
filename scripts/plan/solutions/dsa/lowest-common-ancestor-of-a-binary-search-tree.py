"""Lowest common ancestor of a binary search tree

Approach:
Use the BST order. If both values are smaller than the node go left, if both are larger go right; otherwise the paths split here and this node is the LCA.

Complexity:
O(h) time, O(1) space.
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
    def lowestCommonAncestor(self, root, p, q):
        node = root
        while node:
            if p.val < node.val and q.val < node.val:
                node = node.left
            elif p.val > node.val and q.val > node.val:
                node = node.right
            else:
                return node
        return None


if __name__ == "__main__":
    root = build([6, 2, 8, 0, 4, 7, 9, None, None, 3, 5])
    s = Solution()
    assert s.lowestCommonAncestor(root, TreeNode(2), TreeNode(8)).val == 6
    assert s.lowestCommonAncestor(root, TreeNode(2), TreeNode(4)).val == 2
    print("all tests passed")
