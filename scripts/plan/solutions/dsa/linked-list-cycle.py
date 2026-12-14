"""Linked list cycle

Approach:
Floyd's tortoise and hare: a slow pointer moves one step, a fast pointer two. If there's a cycle they meet; if fast reaches the end there isn't one.

Complexity:
O(n) time, O(1) space.
"""
class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next


def build(values):
    head = None
    for v in reversed(values):
        head = ListNode(v, head)
    return head


def to_list(head):
    out = []
    while head:
        out.append(head.val)
        head = head.next
    return out


class Solution:
    def hasCycle(self, head) -> bool:
        slow = fast = head
        while fast and fast.next:
            slow = slow.next
            fast = fast.next.next
            if slow is fast:
                return True
        return False


if __name__ == "__main__":
    head = build([3, 2, 0, -4])
    assert Solution().hasCycle(head) is False
    head.next.next.next.next = head.next  # tail points back to node 1
    assert Solution().hasCycle(head) is True
    print("all tests passed")
