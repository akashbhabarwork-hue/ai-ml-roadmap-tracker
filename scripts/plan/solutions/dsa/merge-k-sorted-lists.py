"""Merge k sorted lists

Approach:
Push the head of each list into a min-heap keyed by value (with an index to break ties). Pop the smallest, attach it, and push its successor.

Complexity:
O(N log k) time for N nodes and k lists, O(k) space.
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

import heapq


class Solution:
    def mergeKLists(self, lists):
        heap = [(node.val, i, node) for i, node in enumerate(lists) if node]
        heapq.heapify(heap)
        dummy = tail = ListNode()
        while heap:
            _, i, node = heapq.heappop(heap)
            tail.next = tail = node
            if node.next:
                heapq.heappush(heap, (node.next.val, i, node.next))
        return dummy.next


if __name__ == "__main__":
    lists = [build([1, 4, 5]), build([1, 3, 4]), build([2, 6])]
    assert to_list(Solution().mergeKLists(lists)) == [1, 1, 2, 3, 4, 4, 5, 6]
    assert to_list(Solution().mergeKLists([])) == []
    print("all tests passed")
