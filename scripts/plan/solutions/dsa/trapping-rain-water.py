"""Trapping rain water

Approach:
Water above a bar is `min(max height to its left, max height to its right) - height`. With two pointers, the side with the smaller running max is the one that's limited, so settle that side and move it inwards.

Complexity:
O(n) time, O(1) space.
"""
from typing import List


class Solution:
    def trap(self, height: List[int]) -> int:
        i, j = 0, len(height) - 1
        left_max = right_max = water = 0
        while i < j:
            left_max = max(left_max, height[i])
            right_max = max(right_max, height[j])
            if left_max < right_max:
                water += left_max - height[i]
                i += 1
            else:
                water += right_max - height[j]
                j -= 1
        return water


if __name__ == "__main__":
    s = Solution()
    assert s.trap([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]) == 6
    assert s.trap([4, 2, 0, 3, 2, 5]) == 9
    print("all tests passed")
