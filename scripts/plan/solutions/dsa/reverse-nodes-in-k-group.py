"""Reverse nodes in k group

Approach:
Process the list k nodes at a time. Check that k nodes remain; if so, reverse that group in place and connect the node before the group to the new group head, and the old group head (now the tail) to the rest.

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
    def reverseKGroup(self, head, k: int):
        dummy = ListNode(0, head)
        group_prev = dummy
        while True:
            kth = group_prev
            for _ in range(k):
                kth = kth.next
                if not kth:
                    return dummy.next
            group_next = kth.next
            prev, cur = group_next, group_prev.next
            while cur is not group_next:
                cur.next, prev, cur = prev, cur, cur.next
            old_head = group_prev.next
            group_prev.next = kth
            group_prev = old_head


if __name__ == "__main__":
    assert to_list(Solution().reverseKGroup(build([1, 2, 3, 4, 5]), 2)) == [2, 1, 4, 3, 5]
    assert to_list(Solution().reverseKGroup(build([1, 2, 3, 4, 5]), 3)) == [3, 2, 1, 4, 5]
    print("all tests passed")
