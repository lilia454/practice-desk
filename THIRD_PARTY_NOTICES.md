# 第三方组件与内容许可说明

本文件说明本项目的第三方内容/组件。项目自身代码和原创内容的许可见 [LICENSE](LICENSE)。以下不构成法律意见；对外分发前请自行核对对应许可原文。

## CSES 1621《Distinct Numbers》题面

- 来源：CSES Problem Set，题号 1621，<https://cses.fi/problemset/task/1621/>
- 原署名：CSES Problem Set（原题页面未单列单题作者）
- 许可：Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International（CC BY-NC-SA 4.0）
  <https://creativecommons.org/licenses/by-nc-sa/4.0/>
- 本项目的改动：中文翻译并简化题面、调整标题、保留原样例；额外测试及参考实现为自行编写。
- 详细说明见 [cses/NOTICE.md](cses/NOTICE.md)。再分发题面翻译及原样例时请保留署名、链接和许可，注明改动，不得用于商业目的，并以相同许可共享改编内容。

## 随 EXE 分发的组件

以下组件适用于项目构建出的 Windows 可执行文件（如果只阅读或分发源代码，则大多不是运行时依赖）：

| 组件 | 本项目验证版本 | 许可 |
|---|---|---|
| Python | 3.13.7 | Python Software Foundation License Version 2；<https://docs.python.org/3/license.html> |
| PySide6-Essentials / shiboken6 | 6.12.1 | 包元数据标注 `LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only`；<https://doc.qt.io/qtforpython-6/licenses.html> |
| Qt 6（QtCore / QtGui / QtWidgets / QtNetwork） | 随 PySide6 6.12.1 | LGPL-3.0 / GPL-3.0 / 商业许可；<https://doc.qt.io/qt-6/licensing.html> |
| pywin32 | 312 | Python Software Foundation License；<https://pypi.org/project/pywin32/> |
| PyInstaller bootloader | 6.15.0 | GPL-2.0-or-later，带允许构建并分发非自由程序的 bootloader 例外；<https://pyinstaller.org/en/stable/license.html> |

本项目未修改上述第三方组件的源码。PySide6/Qt 使用 LGPL 选项时，分发者需要遵守 LGPL 的许可告知、源码提供/获取方式及允许用户替换库等要求；若不想处理这些义务，可以在构建前自行评估改用 GPL/商业许可或更换界面库。首次公开发布建议先以源代码为主，Release 中附上本说明和对应许可文本。

## 开发辅助工具（不在应用中运行）

- Pillow 11.3.0（仅用于生成 `assets/algorithm_study.ico`，未随 EXE 运行）。
- PyInstaller 6.15.0（仅用于打包）。
