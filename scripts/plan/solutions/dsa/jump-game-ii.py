"""Jump game ii

Approach:
BFS by levels without a queue: the current jump covers indexes up to `end`. While scanning that range, track the furthest reach; when you hit `end`, take one more jump and set `end` to that furthest reach.

Complexity:
O(n) time, O(1) space.
"""
from typing import List


class Solution:
    def jump(self, nums: List[int]) -> int:
        jumps = end = furthest = 0
        for i in range(len(nums) - 1):
            furthest = max(furthest, i + nums[i])
            if i == end:
                jumps += 1
                end = furthest
        return jumps


if __name__ == "__main__":
    s = Solution()
    assert s.jump([2, 3, 1, 1, 4]) == 2
    assert s.jump([2, 3, 0, 1, 4]) == 2
    assert s.jump([0]) == 0
    print("all tests passed")
