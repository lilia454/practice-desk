// Reference solution for CSES 1621 Distinct Numbers.
// Approach: unordered_set.
// Complexity: expected O(n) time, O(n) extra space.
// Self-written reference code; not CSES official content.
#include <cstddef>
#include <iostream>
#include <unordered_set>

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);

    int n;
    if (!(std::cin >> n)) {
        return 0;
    }

    std::unordered_set<int> seen;
    seen.reserve(static_cast<std::size_t>(n) * 2);
    for (int i = 0; i < n; ++i) {
        int x;
        std::cin >> x;
        seen.insert(x);
    }

    std::cout << seen.size() << '\n';
    return 0;
}
