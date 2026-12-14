"""Detect squares

Approach:
Count points. For a query (x, y), every stored point (px, py) with |px - x| == |py - y| != 0 can be the opposite corner; multiply the counts of the two other corners.

Complexity:
add O(1); count O(number of distinct points).
"""
from collections import Counter
from typing import List


class DetectSquares:
    def __init__(self):
        self.points = Counter()

    def add(self, point: List[int]) -> None:
        self.points[tuple(point)] += 1

    def count(self, point: List[int]) -> int:
        x, y = point
        total = 0
        for (px, py), c in self.points.items():
            if abs(px - x) != abs(py - y) or px == x:
                continue
            total += c * self.points[(x, py)] * self.points[(px, y)]
        return total


if __name__ == "__main__":
    d = DetectSquares()
    d.add([3, 10]); d.add([11, 2]); d.add([3, 2])
    assert d.count([11, 10]) == 1
    assert d.count([14, 8]) == 0
    d.add([11, 2])
    assert d.count([11, 10]) == 2
    print("all tests passed")
