"""Container with most water

Approach:
Start with the widest container (both ends). The area is limited by the shorter line, so moving the taller one can never help; always move the shorter line inwards and track the best area.

Complexity:
O(n) time, O(1) space.
"""
from typing import List


class Solution:
    def maxArea(self, height: List[int]) -> int:
        i, j = 0, len(height) - 1
        best = 0
        while i < j:
            best = max(best, (j - i) * min(height[i], height[j]))
            if height[i] < height[j]:
                i += 1
            else:
                j -= 1
        return best


if __name__ == "__main__":
    s = Solution()
    assert s.maxArea([1, 8, 6, 2, 5, 4, 8, 3, 7]) == 49
    assert s.maxArea([1, 1]) == 1
    print("all tests passed")
