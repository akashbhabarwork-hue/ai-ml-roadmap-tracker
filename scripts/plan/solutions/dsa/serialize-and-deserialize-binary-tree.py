"""Serialize and deserialize binary tree

Approach:
Preorder DFS writing `#` for empty children, joined by commas. To rebuild, read the tokens in the same order with an iterator: a value makes a node, then rebuild its left and right.

Complexity:
O(n) time and space for both directions.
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


class Codec:
    def serialize(self, root) -> str:
        out = []

        def walk(node):
            if not node:
                out.append("#")
                return
            out.append(str(node.val))
            walk(node.left)
            walk(node.right)

        walk(root)
        return ",".join(out)

    def deserialize(self, data: str):
        tokens = iter(data.split(","))

        def make():
            tok = next(tokens)
            if tok == "#":
                return None
            node = TreeNode(int(tok))
            node.left = make()
            node.right = make()
            return node

        return make()


if __name__ == "__main__":
    c = Codec()
    s = c.serialize(build([1, 2, 3, None, None, 4, 5]))
    assert s == "1,2,#,#,3,4,#,#,5,#,#"
    assert c.serialize(c.deserialize(s)) == s
    assert c.serialize(c.deserialize(c.serialize(None))) == "#"
    print("all tests passed")
