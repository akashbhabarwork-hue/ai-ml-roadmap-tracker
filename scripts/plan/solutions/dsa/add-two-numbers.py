"""Add two numbers

Approach:
Digits are stored in reverse, so add node by node like on paper, carrying into the next node. Keep going while either list or the carry remains.

Complexity:
O(max(m, n)) time, O(1) extra space besides the result.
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
    def addTwoNumbers(self, l1, l2):
        dummy = tail = ListNode()
        carry = 0
        while l1 or l2 or carry:
            total = carry + (l1.val if l1 else 0) + (l2.val if l2 else 0)
            carry, digit = divmod(total, 10)
            tail.next = ListNode(digit)
            tail = tail.next
            l1 = l1.next if l1 else None
            l2 = l2.next if l2 else None
        return dummy.next


if __name__ == "__main__":
    assert to_list(Solution().addTwoNumbers(build([2, 4, 3]), build([5, 6, 4]))) == [7, 0, 8]
    assert to_list(Solution().addTwoNumbers(build([9, 9, 9, 9]), build([9, 9]))) == [8, 9, 0, 0, 1]
    print("all tests passed")
