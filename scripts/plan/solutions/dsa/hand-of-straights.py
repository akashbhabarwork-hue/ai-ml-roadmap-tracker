"""Hand of straights

Approach:
Count the cards. Take the smallest card left; it must start a group, so remove one of each of the next groupSize values, failing if any is missing.

Complexity:
O(n log n) time, O(n) space.
"""
from collections import Counter
from typing import List


class Solution:
    def isNStraightHand(self, hand: List[int], groupSize: int) -> bool:
        if len(hand) % groupSize:
            return False
        count = Counter(hand)
        for card in sorted(count):
            need = count[card]
            if need == 0:
                continue
            for v in range(card, card + groupSize):
                if count[v] < need:
                    return False
                count[v] -= need
        return True


if __name__ == "__main__":
    s = Solution()
    assert s.isNStraightHand([1, 2, 3, 6, 2, 3, 4, 7, 8], 3) is True
    assert s.isNStraightHand([1, 2, 3, 4, 5], 4) is False
    print("all tests passed")
