"""Median of two sorted arrays

Approach:
Binary search a cut in the shorter array A; the cut in B follows so both left parts hold half the elements. The cut is right when `A_left <= B_right` and `B_left <= A_right`. Then the median comes from the four values around the cuts.

Complexity:
O(log min(m, n)) time, O(1) space.
"""
from typing import List


class Solution:
    def findMedianSortedArrays(self, nums1: List[int], nums2: List[int]) -> float:
        a, b = (nums1, nums2) if len(nums1) <= len(nums2) else (nums2, nums1)
        total = len(a) + len(b)
        half = (total + 1) // 2
        lo, hi = 0, len(a)
        inf = float("inf")
        while lo <= hi:
            i = (lo + hi) // 2  # elements taken from a
            j = half - i  # elements taken from b
            a_left = a[i - 1] if i > 0 else -inf
            a_right = a[i] if i < len(a) else inf
            b_left = b[j - 1] if j > 0 else -inf
            b_right = b[j] if j < len(b) else inf
            if a_left <= b_right and b_left <= a_right:
                if total % 2:
                    return float(max(a_left, b_left))
                return (max(a_left, b_left) + min(a_right, b_right)) / 2
            if a_left > b_right:
                hi = i - 1
            else:
                lo = i + 1
        raise ValueError("inputs must be sorted")


if __name__ == "__main__":
    s = Solution()
    assert s.findMedianSortedArrays([1, 3], [2]) == 2.0
    assert s.findMedianSortedArrays([1, 2], [3, 4]) == 2.5
    assert s.findMedianSortedArrays([], [1]) == 1.0
    print("all tests passed")
