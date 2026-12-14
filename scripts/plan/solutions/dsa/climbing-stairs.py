"""Climbing stairs

Approach:
To reach step i you came from step i-1 or i-2, so ways(i) = ways(i-1) + ways(i-2), which is Fibonacci. Keep only the last two values.

Complexity:
O(n) time, O(1) space.
"""
class Solution:
    def climbStairs(self, n: int) -> int:
        a, b = 1, 1  # ways to reach step 0 and step 1
        for _ in range(n - 1):
            a, b = b, a + b
        return b


if __name__ == "__main__":
    s = Solution()
    assert s.climbStairs(1) == 1
    assert s.climbStairs(2) == 2
    assert s.climbStairs(3) == 3
    assert s.climbStairs(10) == 89
    print("all tests passed")
