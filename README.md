# 刷题台 · Windows 本地判题工作台

面向 C、C++、Python 学习者的 Windows 桌面刷题助手：看题、写代码、本地编译/运行/判题，卡住时可以调用 AI 获取提示；离线编程词典覆盖常用语法、数据结构和经典算法。当前为免费 v0.3.0。

![界面预览](docs/ui-preview.png)

## 功能

- **本地判题**：支持 C、C++、Python；先编译或语法检查，再逐个运行测试；可区分样例/题库测试与错误答案，失败时把输入带回调试区重跑。测试限制：单次运行 3 秒、256 MiB 内存、256 KiB 输出；编译最长 45 秒。
- **IDE 风格界面**：深色工作台、题单侧栏、中央代码编辑器与输入/结果控制台，右侧“题目 / 词典”双面板；代码编辑器支持行号、语法高亮和当前行提示。
- **内置题库**：3 道原创基础题，以及 CSES 1621《Distinct Numbers》的中文翻译题（1 个样例 + 8 个自写边界测试）。
- **离线编程词典**：25 个词条 × C/C++/Python 三语言示例，带大类 / 子类 / 难度三级信息；可按分类和难度筛选，也支持中文别名搜索、按当前语言切换示例；冒泡排序和希尔排序另有“走一趟”演示。
- **导入题库**：导入顶层为 JSON 数组的题库文件；每题包含 `id`、`title`、`statement`、`samples`、`tests`。`samples` 至少 1 个，`tests` 可选；每个测试对象仅含字符串字段 `input` 和 `output`。单文件最大 4 MiB、最多 500 题、每题最多 200 个测试。
- **AI 提示**：支持 DeepSeek、OpenAI、OpenRouter 的 API Key。Key 只保留在本次运行的内存中，不写入设置；发送前提示会包含哪些题面、代码和运行结果。
- **问题反馈**：顶栏「问题反馈」可生成不含 API Key 和代码的环境诊断信息，支持复制、保存到桌面；配置好 Issues 地址后可直接打开 GitHub Issues。
- **本地草稿**：按题目和语言保存草稿与最近输入（Windows QSettings）。

## 快速开始

### 使用发布版 EXE

发布到 GitHub Releases 后，在 Releases 下载 `刷题台.exe` 即可双击运行。EXE 是单文件，已经内置 Python 运行环境、PySide6、词典和题库，**不需要本机安装 Python 或 PySide6 才能打开、查看题目和查词典**。

> EXE 未签名，Windows 首次运行时可能显示 SmartScreen 提示；请确认文件来源可信后再运行。

### 判题所需的本机工具链（重要）

判题器执行用户提交时会调用本机已有的编译器/解释器：

| 提交语言 | 需要本机具备 |
|---|---|
| Python | PATH 中的 `python.exe`（Python 3），或 `py.exe` 启动器 |
| C | PATH 中的 `gcc.exe`，或装好“使用 C++ 的桌面开发”工作负载的 Visual Studio（通过 `vswhere` 定位 MSVC） |
| C++ | PATH 中的 `g++.exe`，或同上 MSVC 工具链 |

缺少工具链时，界面会显示安装提示；看题、查词典和题库导入仍可使用。若希望别人完全不装环境也能判题，需要把可再分发的 Python 与 C/C++ 工具链一并打进 EXE，目前尚未这样做。

### 从源码运行

环境：Windows 10/11 x64；本机验证环境为 Windows 11、Python 3.13.7。

```powershell
python -m pip install -r requirements.txt
python app.py
```

## 构建单文件 EXE

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

等价命令：

```powershell
python -m PyInstaller --noconfirm --clean PracticeDesk.spec
```

输出为 `dist/PracticeDesk.exe`。资源文件 `dictionary.json`、`problems.json`、`cses/NOTICE.md`、`feedback_url.txt` 由 `PracticeDesk.spec` 打入 EXE；图标在 `assets/practice_desk.ico`。

### 打包自检

构建后可以让 EXE 在无界面模式下检查自身数据与判题链路：

```powershell
.\dist\PracticeDesk.exe --self-test "$env:TEMP\practice-desk-selftest.txt"
Get-Content -Encoding UTF8 "$env:TEMP\practice-desk-selftest.txt"
```

自检会验证词典条数（25）、分类元数据、题库（4 题）以及 Python/C/C++ 判题各 1 个用例；需要构建机上有对应工具链。

## 离线词典内容

| 大类 | 子类 / 词条 |
|---|---|
| 排序 | 标准库 / 交换排序（冒泡、快速）/ 插入排序（插入、希尔）/ 选择排序 / 归并排序 |
| 查找 | 二分查找 |
| 基础技巧 | 前缀和、双指针、位运算、滑动窗口 |
| 数据结构 | 线性结构（栈与队列）、并查集 |
| 图论 | 图的遍历、拓扑排序、最短路径（Dijkstra）、最小生成树（Kruskal） |
| 递归与树 | 递归基础、二叉树遍历 |
| 动态规划 | 背包问题（0-1 背包）、序列 DP（LCS） |
| 字符串 | 模式匹配（KMP） |
| 贪心 | 区间调度（活动选择） |
| 语法基础 | 标准输入输出 |

词典共有 10 个大类、23 个分类组合，并带“入门 / 基础 / 进阶”难度标记。所有示例都可以独立编译或运行；算法说明包含适用条件、复杂度和等价写法提示。词典与题库数据是纯 UTF-8 JSON，不依赖外部服务。

## 仓库结构

```text
app.py                      PySide6 主窗口与打包自检
practice.py                 题库加载/导入、题目切换、提交工作线程
judge.py                    编译/运行/隔离与逐用例比对
coach.py                    AI 提示与密钥/接口设置
design.py                   界面主题、代码编辑器、图标
dictionary.json             离线编程词典（25 条）
problems.json               内置题库（4 题）
cses/                       CSES 1621 独立题包、自写参考解、署名与许可说明
assets/                     EXE 图标
docs/                       README 截图
.github/ISSUE_TEMPLATE/     问题反馈模板
feedback_url.txt            在线反馈地址配置（未填写时使用复制/保存反馈文件）
THIRD_PARTY_NOTICES.md      第三方组件与内容许可说明
PracticeDesk.spec           PyInstaller 配置
build.ps1 / requirements.txt
```

## 已知限制与待办

- 判题器按空白切分后与单一预期输出比较，只适合输出唯一的题；输出任意一组合法答案的多解题需要先加 special judge。拓扑排序等可能有多个合法答案的题只适合作为词典示例。
- 尚未实现参考解对比、复杂度对比、AI 判题和按题面生成变式题。
- 用户提交的代码在本地以当前用户权限运行，仅依赖超时、内存限制和 Job Object；不是安全沙箱，不要运行不受信任的代码。
- EXE 目前没有内置编译工具链或独立的 Python 解释器（见上）。
- 当前未签名，也没有自动更新器。

## 内容来源与许可

- 本仓库的源代码、原创题库、原创词典内容和自写测试采用 [MIT License](LICENSE)。另外，下列第三方内容/组件适用各自的许可。
- CSES 1621《Distinct Numbers》的中文翻译题面遵循 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)；原题链接、署名、改动说明见 [cses/NOTICE.md](cses/NOTICE.md)。本项目的 CSES 内容仅适合非商业再分发。
- C/C++/Python 示例均为自写；CSES 额外测试与参考实现为自行编写，没有使用第三方题解仓库代码。
- 发布的 EXE 包含 Python、PySide6/Qt、pywin32 和 PyInstaller bootloader 等第三方组件，许可说明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。对外分发前请先阅读。
- 公开或免费可访问不等于可以批量再分发；若以后从 PTA、OpenJudge、AcWing、洛谷、力扣等平台收录内容，需要先确认授权。

## 反馈

应用顶栏提供「问题反馈」入口：填写问题描述后会生成环境诊断信息（版本、系统、当前题目、语言、最近判题结果、Python/编译器路径、AI 服务名；不包含 API Key 和用户代码），可以一键复制或保存到桌面。

在线反馈使用 GitHub Issues：<https://github.com/lilia454/practice-desk/issues/new>。仓库的 Issues 新建页地址保存在 `feedback_url.txt` 的第一行，构建时会嵌入 EXE；对话框的「打开 GitHub Issues」按钮会自动复制报告到剪贴板。仓库也提供了 [问题反馈模板](.github/ISSUE_TEMPLATE/bug_report.yml)。如果是编译/判题环境问题，请附上操作系统、语言工具链版本和对应题目的运行结果。
