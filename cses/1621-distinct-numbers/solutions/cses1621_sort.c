/* Reference solution for CSES 1621 Distinct Numbers.
 * Approach: sort, then count value changes.
 * Complexity: O(n log n) time, O(n) memory.
 * Self-written reference code; not CSES official content.
 */
#include <stdio.h>
#include <stdlib.h>

static int cmp_int(const void *pa, const void *pb)
{
    int a = *(const int *)pa;
    int b = *(const int *)pb;
    return (a > b) - (a < b);
}

int main(void)
{
    int n;
    if (scanf("%d", &n) != 1) {
        return 0;
    }

    int *a = malloc((size_t)n * sizeof(*a));
    if (a == NULL) {
        return 1;
    }

    for (int i = 0; i < n; ++i) {
        if (scanf("%d", &a[i]) != 1) {
            free(a);
            return 1;
        }
    }

    qsort(a, (size_t)n, sizeof(*a), cmp_int);

    int count = 0;
    for (int i = 0; i < n; ++i) {
        if (i == 0 || a[i] != a[i - 1]) {
            ++count;
        }
    }

    printf("%d\n", count);
    free(a);
    return 0;
}
