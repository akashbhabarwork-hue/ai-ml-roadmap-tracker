"""Daily DSA schedule: NeetCode-150 order, free LeetCode problems only (premium ones left out)."""

TOPICS = [
    ("Arrays and hashing", ["contains-duplicate", "valid-anagram", "two-sum", "group-anagrams", "top-k-frequent-elements", "product-of-array-except-self", "valid-sudoku", "longest-consecutive-sequence"]),
    ("Two pointers", ["valid-palindrome", "two-sum-ii-input-array-is-sorted", "3sum", "container-with-most-water", "trapping-rain-water"]),
    ("Sliding window", ["best-time-to-buy-and-sell-stock", "longest-substring-without-repeating-characters", "longest-repeating-character-replacement", "permutation-in-string", "minimum-window-substring", "sliding-window-maximum"]),
    ("Stack", ["valid-parentheses", "min-stack", "evaluate-reverse-polish-notation", "generate-parentheses", "daily-temperatures", "car-fleet", "largest-rectangle-in-histogram"]),
    ("Binary search", ["binary-search", "search-a-2d-matrix", "koko-eating-bananas", "find-minimum-in-rotated-sorted-array", "search-in-rotated-sorted-array", "time-based-key-value-store", "median-of-two-sorted-arrays"]),
    ("Linked list", ["reverse-linked-list", "merge-two-sorted-lists", "linked-list-cycle", "reorder-list", "remove-nth-node-from-end-of-list", "copy-list-with-random-pointer", "add-two-numbers", "find-the-duplicate-number", "lru-cache", "merge-k-sorted-lists", "reverse-nodes-in-k-group"]),
    ("Trees", ["invert-binary-tree", "maximum-depth-of-binary-tree", "diameter-of-binary-tree", "balanced-binary-tree", "same-tree", "subtree-of-another-tree", "lowest-common-ancestor-of-a-binary-search-tree", "binary-tree-level-order-traversal", "binary-tree-right-side-view", "count-good-nodes-in-binary-tree", "validate-binary-search-tree", "kth-smallest-element-in-a-bst", "construct-binary-tree-from-preorder-and-inorder-traversal", "binary-tree-maximum-path-sum", "serialize-and-deserialize-binary-tree"]),
    ("Tries", ["implement-trie-prefix-tree", "design-add-and-search-words-data-structure", "word-search-ii"]),
    ("Heap and priority queue", ["kth-largest-element-in-a-stream", "last-stone-weight", "k-closest-points-to-origin", "kth-largest-element-in-an-array", "task-scheduler", "design-twitter", "find-median-from-data-stream"]),
    ("Backtracking", ["subsets", "combination-sum", "permutations", "subsets-ii", "combination-sum-ii", "word-search", "palindrome-partitioning", "letter-combinations-of-a-phone-number", "n-queens"]),
    ("Graphs", ["number-of-islands", "max-area-of-island", "clone-graph", "rotting-oranges", "pacific-atlantic-water-flow", "surrounded-regions", "course-schedule", "course-schedule-ii", "redundant-connection", "word-ladder"]),
    ("Advanced graphs", ["network-delay-time", "min-cost-to-connect-all-points", "reconstruct-itinerary", "swim-in-rising-water", "cheapest-flights-within-k-stops"]),
    ("1-D dynamic programming", ["climbing-stairs", "min-cost-climbing-stairs", "house-robber", "house-robber-ii", "longest-palindromic-substring", "palindromic-substrings", "decode-ways", "coin-change", "maximum-product-subarray", "word-break", "longest-increasing-subsequence", "partition-equal-subset-sum"]),
    ("2-D dynamic programming", ["unique-paths", "longest-common-subsequence", "best-time-to-buy-and-sell-stock-with-cooldown", "coin-change-ii", "target-sum", "interleaving-string", "longest-increasing-path-in-a-matrix", "edit-distance", "distinct-subsequences", "burst-balloons", "regular-expression-matching"]),
    ("Greedy", ["maximum-subarray", "jump-game", "jump-game-ii", "gas-station", "hand-of-straights", "merge-triplets-to-form-target-triplet", "partition-labels", "valid-parenthesis-string"]),
    ("Intervals", ["insert-interval", "merge-intervals", "non-overlapping-intervals", "minimum-interval-to-include-each-query"]),
    ("Math and geometry", ["rotate-image", "spiral-matrix", "set-matrix-zeroes", "happy-number", "plus-one", "powx-n", "multiply-strings", "detect-squares"]),
    ("Bit manipulation", ["single-number", "number-of-1-bits", "counting-bits", "reverse-bits", "missing-number", "sum-of-two-integers", "reverse-integer"]),
]

HARD = {
    "trapping-rain-water", "minimum-window-substring", "sliding-window-maximum", "largest-rectangle-in-histogram",
    "median-of-two-sorted-arrays", "merge-k-sorted-lists", "reverse-nodes-in-k-group", "binary-tree-maximum-path-sum",
    "serialize-and-deserialize-binary-tree", "word-search-ii", "find-median-from-data-stream", "n-queens", "word-ladder",
    "reconstruct-itinerary", "swim-in-rising-water", "longest-increasing-path-in-a-matrix", "distinct-subsequences",
    "burst-balloons", "regular-expression-matching", "minimum-interval-to-include-each-query",
}

SPECIAL_NAMES = {
    "3sum": "3Sum", "two-sum-ii-input-array-is-sorted": "Two Sum II - Input Array Is Sorted", "lru-cache": "LRU Cache",
    "powx-n": "Pow(x, n)", "number-of-1-bits": "Number of 1 Bits", "implement-trie-prefix-tree": "Implement Trie (Prefix Tree)",
    "kth-smallest-element-in-a-bst": "Kth Smallest Element in a BST", "lowest-common-ancestor-of-a-binary-search-tree": "Lowest Common Ancestor of a BST",
    "best-time-to-buy-and-sell-stock-with-cooldown": "Best Time to Buy and Sell Stock with Cooldown", "coin-change-ii": "Coin Change II",
    "house-robber-ii": "House Robber II", "jump-game-ii": "Jump Game II", "subsets-ii": "Subsets II", "combination-sum-ii": "Combination Sum II",
    "course-schedule-ii": "Course Schedule II", "word-search-ii": "Word Search II", "design-add-and-search-words-data-structure": "Design Add and Search Words Data Structure",
    "construct-binary-tree-from-preorder-and-inorder-traversal": "Construct Binary Tree from Preorder and Inorder Traversal",
}
SMALL = {"of", "and", "a", "in", "to", "from", "with", "the", "for", "by", "is"}


def name(slug):
    if slug in SPECIAL_NAMES:
        return SPECIAL_NAMES[slug]
    words = slug.split("-")
    return " ".join(w if (i and w in SMALL) else w[:1].upper() + w[1:] for i, w in enumerate(words))


def schedule(days=60):
    """Split the ordered problem list into `days` chunks of 2 or 3 problems, keeping order."""
    flat = [(topic, slug) for topic, slugs in TOPICS for slug in slugs]
    n = len(flat)
    out, i = [], 0
    for d in range(days):
        end = round(n * (d + 1) / days)
        out.append(flat[i:end])
        i = end
    return out
