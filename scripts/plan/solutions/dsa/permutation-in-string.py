"""Permutation in string

Approach:
Slide a window of length `len(s1)` over `s2`, keeping letter counts for the window. The window is a permutation of `s1` when its counts equal `s1`'s counts.

Complexity:
O(n) time (26 compares per step), O(1) space.
"""
class Solution:
    def checkInclusion(self, s1: str, s2: str) -> bool:
        if len(s1) > len(s2):
            return False
        need = [0] * 26
        window = [0] * 26
        for a, b in zip(s1, s2):
            need[ord(a) - 97] += 1
            window[ord(b) - 97] += 1
        if need == window:
            return True
        for i in range(len(s1), len(s2)):
            window[ord(s2[i]) - 97] += 1
            window[ord(s2[i - len(s1)]) - 97] -= 1
            if need == window:
                return True
        return False


if __name__ == "__main__":
    s = Solution()
    assert s.checkInclusion("ab", "eidbaooo") is True
    assert s.checkInclusion("ab", "eidboaoo") is False
    print("all tests passed")
