"""Binary tree maximum path sum

Approach:
DFS returns the best downward path starting at each node, ignoring negative branches (`max(0, child)`). At each node, a path can bend here: node + left gain + right gain. Track the best bend.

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
    def maxPathSum(self, root) -> int:
        best = float("-inf")

        def gain(node) -> int:
            nonlocal best
            if not node:
                return 0
            left = max(gain(node.left), 0)
            right = max(gain(node.right), 0)
            best = max(best, node.val + left + right)
            return node.val + max(left, right)

        gain(root)
        return best


if __name__ == "__main__":
    assert Solution().maxPathSum(build([1, 2, 3])) == 6
    assert Solution().maxPathSum(build([-10, 9, 20, None, None, 15, 7])) == 42
    assert Solution().maxPathSum(build([-3])) == -3
    print("all tests passed")
