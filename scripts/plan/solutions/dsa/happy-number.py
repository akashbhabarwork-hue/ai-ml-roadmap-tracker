"""Happy number

Approach:
Repeatedly replace n by the sum of the squares of its digits. Either it reaches 1 or it loops; detect the loop with a seen set (or Floyd's slow/fast pointers).

Complexity:
O(log n) per step; the sequence quickly falls below a few hundred.
"""
class Solution:
    def isHappy(self, n: int) -> bool:
        seen = set()
        while n != 1 and n not in seen:
            seen.add(n)
            n = sum(int(d) ** 2 for d in str(n))
        return n == 1


if __name__ == "__main__":
    s = Solution()
    assert s.isHappy(19) is True
    assert s.isHappy(2) is False
    print("all tests passed")
