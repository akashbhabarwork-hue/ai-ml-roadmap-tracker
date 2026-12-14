"""Sum of two integers

Approach:
Add without +: XOR gives the sum without carries, AND shifted left gives the carries. Repeat until no carry. Python ints are unbounded, so mask to 32 bits and convert back to a signed value at the end.

Complexity:
O(32) time, O(1) space.
"""
class Solution:
    def getSum(self, a: int, b: int) -> int:
        mask = 0xFFFFFFFF
        while b & mask:
            a, b = (a ^ b) & mask, ((a & b) << 1) & mask
        a &= mask
        return a if a <= 0x7FFFFFFF else ~(a ^ mask)


if __name__ == "__main__":
    s = Solution()
    assert s.getSum(1, 2) == 3
    assert s.getSum(2, 3) == 5
    assert s.getSum(-1, 1) == 0
    assert s.getSum(-5, -7) == -12
    print("all tests passed")
