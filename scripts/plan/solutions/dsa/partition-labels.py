"""Partition labels

Approach:
Record the last index of each letter. Walk the string extending the current part's end to the last index of every letter seen; when you reach that end, close the part.

Complexity:
O(n) time, O(1) space (26 letters).
"""
from typing import List


class Solution:
    def partitionLabels(self, s: str) -> List[int]:
        last = {ch: i for i, ch in enumerate(s)}
        sizes, start, end = [], 0, 0
        for i, ch in enumerate(s):
            end = max(end, last[ch])
            if i == end:
                sizes.append(end - start + 1)
                start = i + 1
        return sizes


if __name__ == "__main__":
    s = Solution()
    assert s.partitionLabels("ababcbacadefegdehijhklij") == [9, 7, 8]
    assert s.partitionLabels("eccbbbbdec") == [10]
    print("all tests passed")
