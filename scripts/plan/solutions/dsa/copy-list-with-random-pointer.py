"""Copy list with random pointer

Approach:
Two passes with a dict from old node to new node: first create every copy, then set each copy's `next` and `random` by looking up the old pointers.

Complexity:
O(n) time, O(n) space.
"""
class Node:
    def __init__(self, x: int, next=None, random=None):
        self.val = int(x)
        self.next = next
        self.random = random


class Solution:
    def copyRandomList(self, head):
        copy = {None: None}
        node = head
        while node:
            copy[node] = Node(node.val)
            node = node.next
        node = head
        while node:
            copy[node].next = copy[node.next]
            copy[node].random = copy[node.random]
            node = node.next
        return copy[head]


if __name__ == "__main__":
    a, b, c = Node(7), Node(13), Node(11)
    a.next, b.next = b, c
    b.random, c.random = a, b
    new = Solution().copyRandomList(a)
    assert new is not a and new.val == 7 and new.next.val == 13
    assert new.next.random is new and new.next.next.random is new.next
    print("all tests passed")
