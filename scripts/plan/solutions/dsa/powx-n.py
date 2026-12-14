"""Powx n

Approach:
Fast exponentiation: square the base and halve the exponent, multiplying into the result when the current bit of n is 1. For negative n, use 1/x and -n.

Complexity:
O(log n) time, O(1) space.
"""
class Solution:
    def myPow(self, x: float, n: int) -> float:
        if n < 0:
            x, n = 1 / x, -n
        result = 1.0
        while n:
            if n & 1:
                result *= x
            x *= x
            n >>= 1
        return result


if __name__ == "__main__":
    s = Solution()
    assert abs(s.myPow(2.0, 10) - 1024.0) < 1e-9
    assert abs(s.myPow(2.1, 3) - 9.261) < 1e-9
    assert abs(s.myPow(2.0, -2) - 0.25) < 1e-9
    print("all tests passed")
