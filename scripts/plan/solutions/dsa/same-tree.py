"""Same tree

Approach:
Two trees are the same if both are empty, or both roots have equal values and their left subtrees and right subtrees are the same.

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
    def isSameTree(self, p, q) -> bool:
        if not p or not q:
            return p is q
        return p.val == q.val and self.isSameTree(p.left, q.left) and self.isSameTree(p.right, q.right)


if __name__ == "__main__":
    s = Solution()
    assert s.isSameTree(build([1, 2, 3]), build([1, 2, 3])) is True
    assert s.isSameTree(build([1, 2]), build([1, None, 2])) is False
    print("all tests passed")
