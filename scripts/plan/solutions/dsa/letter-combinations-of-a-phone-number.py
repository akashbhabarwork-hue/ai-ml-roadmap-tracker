"""Letter combinations of a phone number

Approach:
Backtracking over the digits: for each digit, try each of its letters and recurse to the next digit. (Or build iteratively by extending every partial string.)

Complexity:
O(4^n · n) time, O(n) recursion depth.
"""
from typing import List


class Solution:
    def letterCombinations(self, digits: str) -> List[str]:
        if not digits:
            return []
        keys = {"2": "abc", "3": "def", "4": "ghi", "5": "jkl", "6": "mno", "7": "pqrs", "8": "tuv", "9": "wxyz"}
        out = []

        def go(i: int, cur: str) -> None:
            if i == len(digits):
                out.append(cur)
                return
            for ch in keys[digits[i]]:
                go(i + 1, cur + ch)

        go(0, "")
        return out


if __name__ == "__main__":
    s = Solution()
    assert s.letterCombinations("23") == ["ad", "ae", "af", "bd", "be", "bf", "cd", "ce", "cf"]
    assert s.letterCombinations("") == []
    print("all tests passed")
