"""Reverse linked list

Approach:
Walk the list and point each node back at the previous one. Keep `prev`, `cur` and the saved `next`.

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
    def reverseList(self, head):
        prev = None
        cur = head
        while cur:
            nxt = cur.next
            cur.next = prev
            prev, cur = cur, nxt
        return prev


if __name__ == "__main__":
    assert to_list(Solution().reverseList(build([1, 2, 3, 4, 5]))) == [5, 4, 3, 2, 1]
    assert to_list(Solution().reverseList(None)) == []
    print("all tests passed")
