"""Reverse bits

Approach:
Shift the result left and push in the lowest bit of n, 32 times.

Complexity:
O(32) time, O(1) space.
"""
class Solution:
    def reverseBits(self, n: int) -> int:
        result = 0
        for _ in range(32):
            result = (result << 1) | (n & 1)
            n >>= 1
        return result


if __name__ == "__main__":
    s = Solution()
    assert s.reverseBits(0b00000010100101000001111010011100) == 964176192
    assert s.reverseBits(0b11111111111111111111111111111101) == 3221225471
    print("all tests passed")
