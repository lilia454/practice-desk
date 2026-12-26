// Reference solution for CSES 1621 Distinct Numbers.
// Approach: sort, then count value changes.
// Complexity: O(n log n) time, O(n) memory.
// Self-written reference code; not CSES official content.
#include <algorithm>
#include <iostream>
#include <vector>

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);

    int n;
    if (!(std::cin >> n)) {
        return 0;
    }

    std::vector<int> values(n);
    for (int& x : values) {
        std::cin >> x;
    }

    std::sort(values.begin(), values.end());

    int count = 0;
    for (int i = 0; i < n; ++i) {
        if (i == 0 || values[i] != values[i - 1]) {
            ++count;
        }
    }

    std::cout << count << '\n';
    return 0;
}
