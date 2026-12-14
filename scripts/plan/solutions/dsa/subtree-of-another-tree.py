"""Subtree of another tree

Approach:
For every node of the big tree, check whether the tree rooted there is the same as `subRoot` (Same Tree). Interview follow-up: serialise both trees and use string matching for O(m + n).

Complexity:
O(m·n) time worst case, O(h) space.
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
    def isSubtree(self, root, subRoot) -> bool:
        def same(a, b) -> bool:
            if not a or not b:
                return a is b
            return a.val == b.val and same(a.left, b.left) and same(a.right, b.right)

        if not root:
            return False
        return same(root, subRoot) or self.isSubtree(root.left, subRoot) or self.isSubtree(root.right, subRoot)


if __name__ == "__main__":
    s = Solution()
    assert s.isSubtree(build([3, 4, 5, 1, 2]), build([4, 1, 2])) is True
    assert s.isSubtree(build([3, 4, 5, 1, 2, None, None, None, None, 0]), build([4, 1, 2])) is False
    print("all tests passed")
