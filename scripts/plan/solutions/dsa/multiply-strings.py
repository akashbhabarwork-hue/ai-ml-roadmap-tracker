"""Multiply strings

Approach:
Grade-school multiplication: digit i of num1 times digit j of num2 lands at position i + j + 1 of a result array of length m + n. Add products, carry, then strip leading zeros.

Complexity:
O(m·n) time, O(m + n) space.
"""
class Solution:
    def multiply(self, num1: str, num2: str) -> str:
        if num1 == "0" or num2 == "0":
            return "0"
        res = [0] * (len(num1) + len(num2))
        for i in range(len(num1) - 1, -1, -1):
            for j in range(len(num2) - 1, -1, -1):
                total = int(num1[i]) * int(num2[j]) + res[i + j + 1]
                res[i + j + 1] = total % 10
                res[i + j] += total // 10
        return "".join(map(str, res)).lstrip("0")


if __name__ == "__main__":
    s = Solution()
    assert s.multiply("2", "3") == "6"
    assert s.multiply("123", "456") == "56088"
    assert s.multiply("0", "52") == "0"
    print("all tests passed")
