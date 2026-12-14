"""Kth smallest element in a bst

Approach:
An in-order traversal of a BST visits values in sorted order. Do it iteratively with a stack and stop at the k-th visit.

Complexity:
O(h + k) time, O(h) space.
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
    def kthSmallest(self, root, k: int) -> int:
        stack, node = [], root
        while stack or node:
            while node:
                stack.append(node)
                node = node.left
            node = stack.pop()
            k -= 1
            if k == 0:
                return node.val
            node = node.right
        raise ValueError("k is larger than the tree")


if __name__ == "__main__":
    assert Solution().kthSmallest(build([3, 1, 4, None, 2]), 1) == 1
    assert Solution().kthSmallest(build([5, 3, 6, 2, 4, None, None, 1]), 3) == 3
    print("all tests passed")
