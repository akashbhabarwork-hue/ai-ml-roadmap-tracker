"""Binary tree right side view

Approach:
Level-order BFS; the last node of each level is the one visible from the right.

Complexity:
O(n) time, O(w) space.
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
    def rightSideView(self, root):
        out = []
        q = deque([root] if root else [])
        while q:
            for i in range(len(q)):
                node = q.popleft()
                if node.left:
                    q.append(node.left)
                if node.right:
                    q.append(node.right)
            out.append(node.val)  # last node of the level
        return out


if __name__ == "__main__":
    assert Solution().rightSideView(build([1, 2, 3, None, 5, None, 4])) == [1, 3, 4]
    assert Solution().rightSideView(build([1, 2])) == [1, 2]
    print("all tests passed")
