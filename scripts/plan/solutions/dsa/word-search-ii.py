"""Word search ii

Approach:
Put all words in a trie, then DFS from every cell, following trie edges only. Store the word at its end node so a hit is O(1); remove it after finding it, and prune empty trie branches so later searches stay fast.

Complexity:
O(m·n·4·3^(L-1)) time in the worst case, O(total word length) space.
"""
from typing import List


class Solution:
    def findWords(self, board: List[List[str]], words: List[str]) -> List[str]:
        trie = {}
        for w in words:
            node = trie
            for ch in w:
                node = node.setdefault(ch, {})
            node["$"] = w
        rows, cols = len(board), len(board[0])
        found = []

        def dfs(r, c, parent):
            ch = board[r][c]
            node = parent[ch]
            word = node.pop("$", None)
            if word:
                found.append(word)
            board[r][c] = "#"
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and board[nr][nc] in node:
                    dfs(nr, nc, node)
            board[r][c] = ch
            if not node:
                parent.pop(ch)  # prune a finished branch

        for r in range(rows):
            for c in range(cols):
                if board[r][c] in trie:
                    dfs(r, c, trie)
        return found


if __name__ == "__main__":
    board = [list("oaan"), list("etae"), list("ihkr"), list("iflv")]
    assert sorted(Solution().findWords(board, ["oath", "pea", "eat", "rain"])) == ["eat", "oath"]
    assert Solution().findWords([list("ab"), list("cd")], ["abcb"]) == []
    print("all tests passed")
