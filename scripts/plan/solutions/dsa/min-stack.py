"""Min stack

Approach:
Store pairs `(value, minimum so far)` on one stack. The current minimum is always the second item of the top pair, so every operation is O(1).

Complexity:
O(1) per operation, O(n) space.
"""
class MinStack:
    def __init__(self):
        self.stack = []  # (value, min of the stack up to here)

    def push(self, val: int) -> None:
        current_min = min(val, self.stack[-1][1]) if self.stack else val
        self.stack.append((val, current_min))

    def pop(self) -> None:
        self.stack.pop()

    def top(self) -> int:
        return self.stack[-1][0]

    def getMin(self) -> int:
        return self.stack[-1][1]


if __name__ == "__main__":
    st = MinStack()
    st.push(-2)
    st.push(0)
    st.push(-3)
    assert st.getMin() == -3
    st.pop()
    assert st.top() == 0
    assert st.getMin() == -2
    print("all tests passed")
