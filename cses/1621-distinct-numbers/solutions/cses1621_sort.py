"""Reference solution for CSES 1621 Distinct Numbers.

Approach: sort, then count value changes.
Complexity: O(n log n) time, O(n) memory.
Self-written reference code; not CSES official content.
"""

import sys


def main() -> None:
    data = list(map(int, sys.stdin.buffer.read().split()))
    if not data:
        return
    n = data[0]
    values = data[1 : 1 + n]
    values.sort()

    count = 0
    for i, x in enumerate(values):
        if i == 0 or x != values[i - 1]:
            count += 1
    print(count)


if __name__ == "__main__":
    main()
