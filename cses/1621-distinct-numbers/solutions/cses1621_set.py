"""Reference solution for CSES 1621 Distinct Numbers.

Approach: built-in set.
Complexity: expected O(n) time, O(n) extra space.
Self-written reference code; not CSES official content.
"""

import sys


def main() -> None:
    data = list(map(int, sys.stdin.buffer.read().split()))
    if not data:
        return
    n = data[0]
    values = data[1 : 1 + n]
    print(len(set(values)))


if __name__ == "__main__":
    main()
