"""Counting bits

Approach:
bits(i) = bits(i >> 1) + (i & 1): dropping the last bit gives a smaller number you've already counted.

Complexity:
O(n) time, O(n) space for the output.
"""
from typing import List


class Solution:
    def countBits(self, n: int) -> List[int]:
        out = [0] * (n + 1)
        for i in range(1, n + 1):
            out[i] = out[i >> 1] + (i & 1)
        return out


if __name__ == "__main__":
    s = Solution()
    assert s.countBits(2) == [0, 1, 1]
    assert s.countBits(5) == [0, 1, 1, 2, 1, 2]
    print("all tests passed")
