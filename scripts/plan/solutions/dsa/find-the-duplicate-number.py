"""Find the duplicate number

Approach:
Treat `i -> nums[i]` as a linked list; the duplicate value is where a cycle starts. Floyd's algorithm: find a meeting point, then walk one pointer from the start and one from the meeting point; they meet at the cycle entrance.

Complexity:
O(n) time, O(1) space, without changing the array.
"""
from typing import List


class Solution:
    def findDuplicate(self, nums: List[int]) -> int:
        slow = fast = 0
        while True:
            slow = nums[slow]
            fast = nums[nums[fast]]
            if slow == fast:
                break
        slow = 0
        while slow != fast:
            slow = nums[slow]
            fast = nums[fast]
        return slow


if __name__ == "__main__":
    s = Solution()
    assert s.findDuplicate([1, 3, 4, 2, 2]) == 2
    assert s.findDuplicate([3, 1, 3, 4, 2]) == 3
    assert s.findDuplicate([3, 3, 3, 3, 3]) == 3
    print("all tests passed")
