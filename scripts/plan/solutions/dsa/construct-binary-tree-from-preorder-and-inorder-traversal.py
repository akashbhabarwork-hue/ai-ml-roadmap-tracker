"""Construct binary tree from preorder and inorder traversal

Approach:
The first preorder value is the root. Its position in the inorder list splits the left and right subtrees. Use a dict for inorder positions and consume preorder with an index, building left before right.

Complexity:
O(n) time, O(n) space.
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

from typing import List


class Solution:
    def buildTree(self, preorder: List[int], inorder: List[int]):
        pos = {v: i for i, v in enumerate(inorder)}
        it = iter(preorder)

        def make(lo: int, hi: int):
            if lo > hi:
                return None
            val = next(it)
            node = TreeNode(val)
            node.left = make(lo, pos[val] - 1)
            node.right = make(pos[val] + 1, hi)
            return node

        return make(0, len(inorder) - 1)


def level_order(root):
    out, q = [], deque([root])
    while q:
        node = q.popleft()
        out.append(node.val if node else None)
        if node:
            q.extend([node.left, node.right])
    while out and out[-1] is None:
        out.pop()
    return out


if __name__ == "__main__":
    t = Solution().buildTree([3, 9, 20, 15, 7], [9, 3, 15, 20, 7])
    assert level_order(t) == [3, 9, 20, None, None, 15, 7]
    print("all tests passed")
