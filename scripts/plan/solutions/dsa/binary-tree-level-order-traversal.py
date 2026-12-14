"""Binary tree level order traversal

Approach:
BFS with a queue. Process the queue one level at a time by taking exactly `len(queue)` nodes per round.

Complexity:
O(n) time, O(w) space for the widest level.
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
    def levelOrder(self, root):
        out = []
        q = deque([root] if root else [])
        while q:
            level = []
            for _ in range(len(q)):
                node = q.popleft()
                level.append(node.val)
                if node.left:
                    q.append(node.left)
                if node.right:
                    q.append(node.right)
            out.append(level)
        return out


if __name__ == "__main__":
    assert Solution().levelOrder(build([3, 9, 20, None, None, 15, 7])) == [[3], [9, 20], [15, 7]]
    assert Solution().levelOrder(None) == []
    print("all tests passed")
