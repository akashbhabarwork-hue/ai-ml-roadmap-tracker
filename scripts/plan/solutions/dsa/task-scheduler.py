"""Task scheduler

Approach:
The most frequent task decides the frame: `(max_count - 1)` gaps of size `n + 1`, plus one slot for each task that shares the maximum count. If there are more tasks than that, no idle time is needed and the answer is just the number of tasks.

Complexity:
O(N) time, O(26) space.
"""
from collections import Counter
from typing import List


class Solution:
    def leastInterval(self, tasks: List[str], n: int) -> int:
        counts = Counter(tasks).values()
        top = max(counts)
        ties = sum(1 for c in counts if c == top)
        return max(len(tasks), (top - 1) * (n + 1) + ties)


if __name__ == "__main__":
    s = Solution()
    assert s.leastInterval(["A", "A", "A", "B", "B", "B"], 2) == 8
    assert s.leastInterval(["A", "C", "A", "B", "D", "B"], 1) == 6
    assert s.leastInterval(["A", "A", "A", "B", "B", "B"], 3) == 10
    print("all tests passed")
