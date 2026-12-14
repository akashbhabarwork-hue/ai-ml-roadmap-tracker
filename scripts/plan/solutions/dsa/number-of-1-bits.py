"""Number of 1 bits

Approach:
`n & (n - 1)` clears the lowest set bit. Count how many times you can do that before n reaches 0.

Complexity:
O(number of set bits) time, O(1) space.
"""
class Solution:
    def hammingWeight(self, n: int) -> int:
        count = 0
        while n:
            n &= n - 1
            count += 1
        return count


if __name__ == "__main__":
    s = Solution()
    assert s.hammingWeight(11) == 3
    assert s.hammingWeight(128) == 1
    assert s.hammingWeight(2147483645) == 30
    print("all tests passed")
