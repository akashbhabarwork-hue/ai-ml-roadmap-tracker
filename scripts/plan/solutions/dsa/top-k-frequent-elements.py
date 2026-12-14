"""Top k frequent elements

Approach:
Count each number, then bucket sort by frequency: bucket `f` holds the numbers that appear `f` times. Walk the buckets from the highest frequency down until you have k numbers. (A heap of size k also works in O(n log k).)

Complexity:
O(n) time, O(n) space.
"""
from collections import Counter
from typing import List


class Solution:
    def topKFrequent(self, nums: List[int], k: int) -> List[int]:
        buckets = [[] for _ in range(len(nums) + 1)]
        for x, f in Counter(nums).items():
            buckets[f].append(x)
        out = []
        for f in range(len(buckets) - 1, 0, -1):
            for x in buckets[f]:
                out.append(x)
                if len(out) == k:
                    return out
        return out


if __name__ == "__main__":
    s = Solution()
    assert sorted(s.topKFrequent([1, 1, 1, 2, 2, 3], 2)) == [1, 2]
    assert s.topKFrequent([1], 1) == [1]
    print("all tests passed")
