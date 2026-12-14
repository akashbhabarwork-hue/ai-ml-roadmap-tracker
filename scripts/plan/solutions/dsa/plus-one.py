"""Plus one

Approach:
Add from the last digit: a 9 becomes 0 and carries; any other digit just increments and you're done. If every digit was 9, put a 1 in front.

Complexity:
O(n) time, O(1) extra space (O(n) only for the all-9s case).
"""
from typing import List


class Solution:
    def plusOne(self, digits: List[int]) -> List[int]:
        for i in range(len(digits) - 1, -1, -1):
            if digits[i] < 9:
                digits[i] += 1
                return digits
            digits[i] = 0
        return [1] + digits


if __name__ == "__main__":
    s = Solution()
    assert s.plusOne([1, 2, 3]) == [1, 2, 4]
    assert s.plusOne([9, 9]) == [1, 0, 0]
    print("all tests passed")
