"""Car fleet

Approach:
Sort cars by position, closest to the target first, and compute each car's arrival time. A car behind that would arrive no later than the fleet in front catches it and joins it; a car that arrives later starts a new fleet.

Complexity:
O(n log n) time, O(n) space.
"""
from typing import List


class Solution:
    def carFleet(self, target: int, position: List[int], speed: List[int]) -> int:
        cars = sorted(zip(position, speed), reverse=True)
        fleets = 0
        slowest = 0.0  # arrival time of the fleet just ahead
        for pos, spd in cars:
            t = (target - pos) / spd
            if t > slowest:
                fleets += 1
                slowest = t
        return fleets


if __name__ == "__main__":
    s = Solution()
    assert s.carFleet(12, [10, 8, 0, 5, 3], [2, 4, 1, 1, 3]) == 3
    assert s.carFleet(10, [3], [3]) == 1
    assert s.carFleet(100, [0, 2, 4], [4, 2, 1]) == 1
    print("all tests passed")
