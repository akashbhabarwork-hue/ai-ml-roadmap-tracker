"""Decode ways

Approach:
ways(i) counts decodings of the first i characters. The last digit alone works if it isn't '0' (add ways(i-1)); the last two digits work if they form 10..26 (add ways(i-2)).

Complexity:
O(n) time, O(1) space.
"""
class Solution:
    def numDecodings(self, s: str) -> int:
        prev2, prev1 = 1, 1 if s[0] != "0" else 0  # ways for prefixes of length i-2 and i-1
        for i in range(1, len(s)):
            cur = prev1 if s[i] != "0" else 0
            if 10 <= int(s[i - 1:i + 1]) <= 26:
                cur += prev2
            prev2, prev1 = prev1, cur
        return prev1


if __name__ == "__main__":
    s = Solution()
    assert s.numDecodings("12") == 2
    assert s.numDecodings("226") == 3
    assert s.numDecodings("06") == 0
    assert s.numDecodings("10") == 1
    print("all tests passed")
