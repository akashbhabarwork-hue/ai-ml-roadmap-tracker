"""Reorder list

Approach:
Three steps: find the middle with slow and fast pointers, reverse the second half, then merge the two halves by alternating nodes.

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
    def reorderList(self, head) -> None:
        if not head:
            return
        slow, fast = head, head.next
        while fast and fast.next:
            slow, fast = slow.next, fast.next.next
        second, slow.next = slow.next, None
        prev = None
        while second:  # reverse the second half
            second.next, prev, second = prev, second, second.next
        first, second = head, prev
        while second:  # weave the halves together
            n1, n2 = first.next, second.next
            first.next, second.next = second, n1
            first, second = n1, n2


if __name__ == "__main__":
    h = build([1, 2, 3, 4])
    Solution().reorderList(h)
    assert to_list(h) == [1, 4, 2, 3]
    h = build([1, 2, 3, 4, 5])
    Solution().reorderList(h)
    assert to_list(h) == [1, 5, 2, 4, 3]
    print("all tests passed")
