"""Validate binary search tree

Approach:
Pass down the open interval `(low, high)` each node must lie in. Going left tightens `high` to the node's value; going right tightens `low`. Checking only parent and child isn't enough.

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
    def isValidBST(self, root) -> bool:
        def ok(node, low, high) -> bool:
            if not node:
                return True
            if not (low < node.val < high):
                return False
            return ok(node.left, low, node.val) and ok(node.right, node.val, high)

        return ok(root, float("-inf"), float("inf"))


if __name__ == "__main__":
    assert Solution().isValidBST(build([2, 1, 3])) is True
    assert Solution().isValidBST(build([5, 1, 4, None, None, 3, 6])) is False
    assert Solution().isValidBST(build([5, 4, 6, None, None, 3, 7])) is False
    print("all tests passed")
