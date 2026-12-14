"""Design twitter

Approach:
Store each user's tweets as `(time, id)` lists and followees as sets. For the news feed, merge the newest tweets of the user and everyone they follow with a heap and take 10, like merging k sorted lists.

Complexity:
postTweet/follow/unfollow O(1); getNewsFeed O(F log F) for F followees.
"""
import heapq
import itertools
from collections import defaultdict
from typing import List


class Twitter:
    def __init__(self):
        self.clock = itertools.count()
        self.tweets = defaultdict(list)  # user -> [(time, tweet id)]
        self.following = defaultdict(set)

    def postTweet(self, userId: int, tweetId: int) -> None:
        self.tweets[userId].append((next(self.clock), tweetId))

    def getNewsFeed(self, userId: int) -> List[int]:
        heap = []
        for u in self.following[userId] | {userId}:
            if self.tweets[u]:
                i = len(self.tweets[u]) - 1
                t, tid = self.tweets[u][i]
                heap.append((-t, tid, u, i))
        heapq.heapify(heap)
        feed = []
        while heap and len(feed) < 10:
            _, tid, u, i = heapq.heappop(heap)
            feed.append(tid)
            if i > 0:
                t, nid = self.tweets[u][i - 1]
                heapq.heappush(heap, (-t, nid, u, i - 1))
        return feed

    def follow(self, followerId: int, followeeId: int) -> None:
        if followerId != followeeId:
            self.following[followerId].add(followeeId)

    def unfollow(self, followerId: int, followeeId: int) -> None:
        self.following[followerId].discard(followeeId)


if __name__ == "__main__":
    tw = Twitter()
    tw.postTweet(1, 5)
    assert tw.getNewsFeed(1) == [5]
    tw.follow(1, 2)
    tw.postTweet(2, 6)
    assert tw.getNewsFeed(1) == [6, 5]
    tw.unfollow(1, 2)
    assert tw.getNewsFeed(1) == [5]
    print("all tests passed")
