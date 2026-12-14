"""Remove nth node from end of list

Approach:
Move a lead pointer n steps ahead of a trailing pointer that starts at a dummy node. Move both until the lead reaches the last node; the trailing pointer is then just before the node to remove.

Complexity:
O(n) time in one pass, O(1) space.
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
    def removeNthFromEnd(self, head, n: int):
        dummy = ListNode(0, head)
        lead = trail = dummy
        for _ in range(n):
            lead = lead.next
        while lead.next:
            lead, trail = lead.next, trail.next
        trail.next = trail.next.next
        return dummy.next


if __name__ == "__main__":
    assert to_list(Solution().removeNthFromEnd(build([1, 2, 3, 4, 5]), 2)) == [1, 2, 3, 5]
    assert to_list(Solution().removeNthFromEnd(build([1]), 1)) == []
    assert to_list(Solution().removeNthFromEnd(build([1, 2]), 1)) == [1]
    print("all tests passed")
