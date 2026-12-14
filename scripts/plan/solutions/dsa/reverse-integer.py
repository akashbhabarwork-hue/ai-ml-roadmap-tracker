"""Reverse integer

Approach:
Pop digits off the absolute value and push them onto the result; restore the sign; return 0 if the result leaves the 32-bit signed range.

Complexity:
O(log x) time, O(1) space.
"""
class Solution:
    def reverse(self, x: int) -> int:
        sign = -1 if x < 0 else 1
        x, result = abs(x), 0
        while x:
            result = result * 10 + x % 10
            x //= 10
        result *= sign
        return result if -2**31 <= result <= 2**31 - 1 else 0


if __name__ == "__main__":
    s = Solution()
    assert s.reverse(123) == 321
    assert s.reverse(-123) == -321
    assert s.reverse(120) == 21
    assert s.reverse(1534236469) == 0
    print("all tests passed")
