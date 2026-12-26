# CSES 1621 · Distinct Numbers（不同整数的个数）

CSES 1621 的中文题面包，包含自写测试和参考实现。来源、署名与许可见 [../NOTICE.md](../NOTICE.md)。

## 文件

- `problem.json`：可直接用当前“导入题库”读取的 JSON 数组，含 1 道题、1 个样例和 8 个额外测试。
- `solutions/cses1621_sort.c`：C 语言，`qsort` 后扫描相邻元素统计不同值；O(n log n) 时间，O(n) 内存。
- `solutions/cses1621_sort.cpp`：C++，`std::sort` 后扫描；O(n log n) 时间，O(n) 内存。
- `solutions/cses1621_set.cpp`：C++，`std::unordered_set` 去重；期望 O(n) 时间，O(n) 额外空间。
- `solutions/cses1621_sort.py`：Python，`list.sort()` 后扫描；O(n log n) 时间，O(n) 内存。
- `solutions/cses1621_set.py`：Python，`set` 去重；期望 O(n) 时间，O(n) 额外空间。

所有参考实现都从标准输入读取数据、向标准输出写出一个整数，彼此独立，可直接编译或运行。额外测试和参考实现为自行编写，未使用 CSES 官方答案或第三方题解代码。

## 测试

样例取自原题。额外测试覆盖：

- n=1；
- n=2 且两个数相同；
- 所有数都不同（升序和降序）；
- 多个数重复出现；
- 最大值 10^9 与最小值 1 同时出现；
- 两个值交替出现。

原题限制为 n ≤ 2 × 10^5、1 ≤ x_i ≤ 10^9，时间 1.00 秒、内存 512 MB。除上述固定用例外，另用生成的最大规模数据做了本地运行核对。

## 验证

已用当前工作区的 `judge` 运行全部样例和额外测试：上述 5 个参考实现全部通过。参考实现和自写测试的许可证由最终仓库的 LICENSE 决定；题面翻译与原样例的 CC BY-NC-SA 4.0 要求见 [../NOTICE.md](../NOTICE.md)。
