import json
import os
import platform
import shutil
import sys
from datetime import datetime
from pathlib import Path

from practice import Practice
from coach import Coach
from design import CodeEditor, STYLE, icon, set_palette

from PySide6.QtCore import QSettings, QStandardPaths, Qt, QTimer, QSize, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QFont, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton,
    QScrollArea, QSplitter, QTabWidget, QVBoxLayout, QWidget,
)


LANGUAGES = {"C++": "cpp", "C": "c", "Python": "python"}
CONTENT = Path(__file__).with_name("dictionary.json")
FEEDBACK_URL_FILE = Path(__file__).with_name("feedback_url.txt")
APP_VERSION = "0.3.0"
MONO = QFont("Cascadia Mono", 11)


def label(text, style=""):
    widget = QLabel(text)
    widget.setObjectName(style)
    widget.setWordWrap(True)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return widget


def walkthrough_text(passes):
    paragraphs = []
    for stage in passes:
        paragraphs.append(stage["description"])
        for step in stage["steps"]:
            paragraphs.append(
                f"第 {step['step']} 步    {step['before']}  →  {step['after']}\n"
                + step["note"]
            )
        paragraphs.append(f"本趟结果    {stage['result']}")
        if stage.get("note"):
            paragraphs.append(stage["note"])
    return "\n\n".join(paragraphs)


def configured_feedback_url():
    env_url = (os.environ.get("PRACTICE_DESK_FEEDBACK_URL") or os.environ.get("ALGORITHM_STUDY_FEEDBACK_URL") or "").strip()
    if env_url:
        return env_url
    candidates = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).with_name("feedback_url.txt"))
    candidates.append(FEEDBACK_URL_FILE)
    for path in candidates:
        try:
            for line in path.read_text(encoding="utf-8-sig").splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    return line
        except OSError:
            continue
    return ""


class Bench(QMainWindow, Practice):
    def __init__(self, entries):
        super().__init__()
        self.entries = entries
        self.settings = QSettings("PracticeDesk", "PracticeDesk")
        self.load_problems()
        self.coach = Coach(self)
        self.lang = self.settings.value("language", "cpp")
        if self.lang not in LANGUAGES.values():
            self.lang = "cpp"
        self.last_selection_source = None
        self.setWindowTitle("刷题台 · 本地判题工作台")
        self.resize(1380, 860)
        self.setMinimumSize(1024, 640)
        self.setWindowIcon(icon("code", "#5fe2c4", 32))

        base = QWidget(objectName="base")
        self.setCentralWidget(base)
        root = QVBoxLayout(base)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.import_action = QAction("导入 JSON 题库…", self)
        self.import_action.triggered.connect(self.import_bank)
        self.assist = QAction("启用学习辅助词典", self, checkable=True)
        self.assist.setChecked(self.settings.value("dictionary", False, type=bool))

        topbar = QFrame(objectName="topbar")
        topbar.setFixedHeight(56)
        tb = QHBoxLayout(topbar)
        tb.setContentsMargins(18, 0, 18, 0)
        tb.setSpacing(10)
        mark = QLabel(objectName="brandMark")
        mark.setFixedSize(32, 32)
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mark.setPixmap(icon("code", "#0a1119", 32).pixmap(QSize(20, 20)))
        tb.addWidget(mark)
        tb.addWidget(label("刷题台", "appBrand"))
        tb.addWidget(label("本地判题 · 编程词典", "appSub"))
        tb.addStretch()
        self.top_import = QPushButton(icon("import", "#9fb8d1", 18), "导入题库", objectName="topAction")
        self.top_import.setToolTip("导入 JSON 题库")
        self.top_import.clicked.connect(self.import_action.trigger)
        self.import_action.changed.connect(lambda: self.top_import.setEnabled(self.import_action.isEnabled()))
        tb.addWidget(self.top_import)
        feedback = QPushButton(icon("feedback", "#9fb8d1", 18), "问题反馈", objectName="topAction")
        feedback.setToolTip("复制或保存反馈信息")
        feedback.clicked.connect(self.show_feedback)
        tb.addWidget(feedback)
        settings_btn = QPushButton(icon("settings", "#9fb8d1", 18), "设置", objectName="topAction")
        settings_btn.clicked.connect(self.preferences)
        tb.addWidget(settings_btn)
        root.addWidget(topbar)

        body = QWidget()
        body_row = QHBoxLayout(body)
        body_row.setContentsMargins(12, 12, 12, 12)
        body_row.setSpacing(12)
        root.addWidget(body, 1)

        self.rail = QFrame(objectName="rail")
        self.rail.setFixedWidth(214)
        rail = QVBoxLayout(self.rail)
        rail.setContentsMargins(12, 16, 12, 12)
        rail.setSpacing(8)
        rail_title_row = QHBoxLayout()
        rail_title_row.addWidget(label("练习题库", "railTitle"))
        rail_title_row.addStretch()
        self.rail_count = label("", "railCount")
        rail_title_row.addWidget(self.rail_count)
        rail.addLayout(rail_title_row)
        self.navigation = QListWidget(objectName="navigation")
        self.navigation.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.navigation.setTextElideMode(Qt.TextElideMode.ElideRight)
        rail.addWidget(self.navigation, 1)
        rail.addWidget(label("选一道题，从读题到通过", "hint"))
        body_row.addWidget(self.rail)

        surface = QWidget()
        page = QVBoxLayout(surface)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(10)
        body_row.addWidget(surface, 1)

        self.compact = QWidget()
        compact_row = QHBoxLayout(self.compact)
        compact_row.setContentsMargins(0, 0, 0, 0)
        compact_row.setSpacing(8)
        self.make_picker(compact_row)
        compact_row.addStretch()
        page.addWidget(self.compact)

        self.split = QSplitter()
        page.addWidget(self.split, 1)

        left = QFrame(objectName="card")
        left.setMinimumWidth(470)
        main = QVBoxLayout(left)
        main.setContentsMargins(14, 12, 14, 12)
        main.setSpacing(8)
        self.title = label("", "heading")
        main.addWidget(self.title)
        self.summary = label("", "summary")
        main.addWidget(self.summary)
        self.language = QComboBox()
        for title, key in LANGUAGES.items():
            self.language.addItem(title, key)
        self.language.setCurrentIndex(self.language.findData(self.lang))
        self.language.setToolTip("当前提交语言")
        self.editor = CodeEditor()
        self.editor.setFont(MONO)
        self.editor.setPlaceholderText("写一个从标准输入读取数据的完整程序…")
        self.editor.setTabStopDistance(36)
        self.editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.make_workbench(main)
        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.status = label("草稿保存在本机", "hint")
        footer.addWidget(self.status)
        footer.addStretch()
        ask = QPushButton(icon("spark", "#d8cbff", 16), "AI 提示", objectName="coach")
        ask.clicked.connect(self.coach.ask)
        footer.addWidget(ask)
        self.lookup = QPushButton("查词典")
        self.lookup.clicked.connect(self.lookup_selection)
        footer.addWidget(self.lookup)
        main.addLayout(footer)
        self.split.addWidget(left)

        self.panel = QFrame(objectName="card")
        self.panel.setMinimumWidth(390)
        side = QVBoxLayout(self.panel)
        side.setContentsMargins(0, 0, 0, 0)
        side.setSpacing(0)
        self.side_tabs = QTabWidget(objectName="sideTabs")

        problem_page = QWidget()
        problem_layout = QVBoxLayout(problem_page)
        problem_layout.setContentsMargins(12, 10, 12, 12)
        problem_layout.setSpacing(6)
        problem_layout.addWidget(label("题目描述", "section"))
        self.statement = QPlainTextEdit(readOnly=True)
        self.statement.setObjectName("reading")
        problem_layout.addWidget(self.statement, 1)
        self.side_tabs.addTab(problem_page, "题目")

        dictionary_page = QWidget()
        dictionary_layout = QVBoxLayout(dictionary_page)
        dictionary_layout.setContentsMargins(12, 10, 12, 12)
        dictionary_layout.setSpacing(8)
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索词条、别名、函数名或考点…")
        self.search.setClearButtonEnabled(True)
        dictionary_layout.addWidget(self.search)
        filter_row = QHBoxLayout()
        filter_row.setSpacing(8)
        self.category_filter = QComboBox()
        self.category_filter.setToolTip("按大类 / 子类筛选词条")
        self.level_filter = QComboBox()
        self.level_filter.setToolTip("按难度筛选词条")
        self.category_filter.setMinimumWidth(180)
        filter_row.addWidget(self.category_filter, 1)
        filter_row.addWidget(self.level_filter)
        dictionary_layout.addLayout(filter_row)
        self.listing = QListWidget()
        self.listing.setMaximumHeight(150)
        self.listing.setMinimumHeight(96)
        dictionary_layout.addWidget(self.listing)
        self.entry_meta = label("", "meta")
        dictionary_layout.addWidget(self.entry_meta)

        self.tabs = QTabWidget()
        info = QScrollArea()
        info.setWidgetResizable(True)
        info.setFrameShape(QFrame.Shape.NoFrame)
        self.description = label("", "dictText")
        self.description.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.description.setMargin(8)
        info.setWidget(self.description)
        self.tabs.addTab(info, "要点与用法")
        code_page = QWidget()
        code_layout = QVBoxLayout(code_page)
        code_layout.setContentsMargins(0, 6, 0, 0)
        code_layout.setSpacing(8)
        self.example = QPlainTextEdit(readOnly=True)
        self.example.setObjectName("exampleCode")
        self.example.setFont(MONO)
        self.example.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        code_layout.addWidget(self.example, 1)
        self.copy = QPushButton("复制当前语言的示例")
        self.copy.clicked.connect(lambda: QApplication.clipboard().setText(self.example.toPlainText()))
        code_layout.addWidget(self.copy)
        self.tabs.addTab(code_page, "经典写法")
        self.trace = QPlainTextEdit(readOnly=True)
        self.trace.setObjectName("reading")
        self.trace.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.tabs.addTab(self.trace, "走一趟")
        dictionary_layout.addWidget(self.tabs, 1)
        self.side_tabs.addTab(dictionary_page, "词典")
        side.addWidget(self.side_tabs)
        self.split.addWidget(self.panel)
        self.split.setSizes([720, 460])
        self.split.setChildrenCollapsible(False)

        self.timer = QTimer(self, singleShot=True, interval=350)
        self.timer.timeout.connect(self.save)
        self.editor.textChanged.connect(self.dirty)
        self.language.currentIndexChanged.connect(self.switch_language)
        self.search.textChanged.connect(self.filter_entries)
        self.category_filter.currentIndexChanged.connect(self.filter_entries)
        self.level_filter.currentIndexChanged.connect(self.filter_entries)
        self.listing.currentRowChanged.connect(self.render)
        self.assist.toggled.connect(self.toggle_dictionary)
        self.editor.selectionChanged.connect(lambda: self.note_selection("editor"))
        self.statement.selectionChanged.connect(lambda: self.note_selection("statement"))
        shortcut = QAction("查词典", self)
        shortcut.setShortcut(QKeySequence("Ctrl+Shift+D"))
        shortcut.triggered.connect(self.lookup_selection)
        self.addAction(shortcut)
        self._fill_dictionary_filters()
        self.toggle_dictionary(self.assist.isChecked())
        self.filter_entries()
        self.restore_task()
        self.picker.currentIndexChanged.connect(self.switch_problem)
        self.navigation.currentRowChanged.connect(self.picker.setCurrentIndex)
        self.picker.currentIndexChanged.connect(self.navigation.setCurrentRow)
        self.fit_navigation()

    def fill_picker(self):
        Practice.fill_picker(self)
        if hasattr(self, "rail_count"):
            self.rail_count.setText(f"{self.picker.count()} 题")

    def _fill_dictionary_filters(self):
        self.category_filter.clear()
        self.category_filter.addItem("全部分类", None)
        order = ["排序", "查找", "基础技巧", "数据结构", "图论", "递归与树", "动态规划", "字符串", "贪心", "语法基础"]
        pairs = []
        for entry in self.entries:
            pair = (entry.get("category", "未分类"), entry.get("subcategory", ""))
            if pair not in pairs:
                pairs.append(pair)
        pairs.sort(key=lambda pair: (order.index(pair[0]) if pair[0] in order else len(order), pair[1]))
        for category, subcategory in pairs:
            key = category + "\t" + subcategory
            self.category_filter.addItem(f"{category} · {subcategory}" if subcategory else category, key)
        self.level_filter.clear()
        self.level_filter.addItem("全部难度", None)
        for level in ("入门", "基础", "进阶"):
            self.level_filter.addItem(level, level)

    def note_selection(self, source):
        widget = self.editor if source == "editor" else self.statement
        if widget.textCursor().hasSelection():
            self.last_selection_source = source

    def preferences(self):
        self.coach.configure(preferences=True)

    def fit_navigation(self):
        wide = self.width() >= 1120
        self.rail.setVisible(wide)
        self.compact.setVisible(not wide)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "compact"):
            self.fit_navigation()

    def dirty(self):
        self.status.setText("正在保存…")
        self.timer.start()

    def save(self):
        self.timer.stop()
        self.settings.setValue(self.draft_key(), self.editor.toPlainText())
        self.settings.setValue("input/" + self.pid, self.stdin.toPlainText())
        self.settings.sync()
        self.status.setText("草稿已保存" if self.settings.status() == QSettings.Status.NoError else "草稿保存失败")

    def switch_language(self):
        self.save()
        self.lang = self.language.currentData()
        self.settings.setValue("language", self.lang)
        self.restore_task()
        self.filter_entries()

    def toggle_dictionary(self, enabled):
        self.settings.setValue("dictionary", enabled)
        self.side_tabs.setTabEnabled(1, enabled)
        self.lookup.setVisible(enabled)
        if not enabled and self.side_tabs.currentIndex() == 1:
            self.side_tabs.setCurrentIndex(0)

    def lookup_selection(self):
        if not self.assist.isChecked():
            self.assist.setChecked(True)
        candidates = [self.statement, self.editor] if self.last_selection_source == "statement" else [self.editor, self.statement]
        selected = ""
        for widget in candidates:
            text = widget.textCursor().selectedText().strip()
            if text:
                selected = text
                break
        if selected:
            self.search.setText(selected)
        self.side_tabs.setCurrentIndex(1)
        self.search.setFocus()
        self.search.selectAll()

    def filter_entries(self, *_):
        term = self.search.text().strip().casefold()
        category = self.category_filter.currentData()
        level = self.level_filter.currentData()
        old = self.listing.currentItem()
        old_title = old.text() if old else ""
        self.listing.clear()
        self.filtered = []
        for entry in self.entries:
            if category is not None and f"{entry.get('category', '未分类')}\t{entry.get('subcategory', '')}" != category:
                continue
            if level is not None and entry.get("level") != level:
                continue
            words = [
                entry["title"], *entry["aliases"], entry["examples"][self.lang]["code"],
                entry.get("category", ""), entry.get("subcategory", ""), entry.get("level", ""),
            ]
            if any(term in word.casefold() for word in words):
                self.filtered.append(entry)
                self.listing.addItem(entry["title"])
        match = self.listing.findItems(old_title, Qt.MatchFlag.MatchExactly)
        if self.filtered:
            self.listing.setCurrentRow(self.listing.row(match[0]) if match else 0)
        else:
            self.render(-1)

    def render(self, row):
        if row < 0:
            self.description.setText("没有找到词条。试试调整分类、难度或搜索词。")
            self.example.clear()
            self.trace.clear()
            self.copy.setEnabled(False)
            self.entry_meta.setText("")
            self.tabs.setCurrentIndex(0)
            self.tabs.setTabEnabled(2, False)
            return
        entry = self.filtered[row]
        sample = entry["examples"][self.lang]
        self.entry_meta.setText(" / ".join(part for part in (
            entry.get("category", ""), entry.get("subcategory", ""), entry.get("level", ""),
        ) if part))
        self.description.setText(sample["usage"] + "\n\n" + entry["explanation"])
        self.example.setPlainText(sample["code"])
        self.copy.setEnabled(True)
        self.trace.setPlainText(walkthrough_text(entry.get("walkthrough", [])))
        has_walkthrough = bool(entry.get("walkthrough"))
        if not has_walkthrough and self.tabs.currentIndex() == 2:
            self.tabs.setCurrentIndex(0)
        self.tabs.setTabEnabled(2, has_walkthrough)

    def build_feedback_report(self, description=""):
        from judge import msvc

        gcc = shutil.which("gcc.exe") or shutil.which("gcc")
        gpp = shutil.which("g++.exe") or shutil.which("g++")
        if not gcc or not gpp:
            try:
                cl, _ = msvc()
            except Exception:
                cl = None
            gcc = gcc or cl or "未找到"
            gpp = gpp or cl or "未找到"
        python = shutil.which("python.exe") or shutil.which("python") or shutil.which("py.exe") or "未找到"
        service = self.coach.service.name if self.coach.service else "未配置"
        lines = [
            "刷题台问题反馈",
            f"版本：{APP_VERSION}",
            f"时间：{datetime.now():%Y-%m-%d %H:%M:%S}",
            f"系统：{platform.platform()}",
            f"当前题目：{self.bank[self.pid]['title']} ({self.pid})",
            f"当前语言：{self.lang}",
            f"最近判题：{self.result_title.text()}",
            f"Python 判题器：{python}",
            f"C 编译器：{gcc}",
            f"C++ 编译器：{gpp}",
            f"AI 服务：{service}（API Key 不包含在本报告中）",
            "",
            "问题描述：",
            description.strip() or "（请填写：你做了什么、期望结果、实际结果）",
            "",
            "复现步骤：",
            "1. ",
            "2. ",
            "3. ",
            "",
            "补充信息（可手动粘贴报错文本或截图）：",
            "",
        ]
        return "\n".join(lines)

    def show_feedback(self):
        url = configured_feedback_url()
        dialog = QDialog(self)
        dialog.setWindowTitle("问题反馈")
        dialog.setMinimumWidth(660)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(8)
        layout.addWidget(label("问题反馈", "heading"))
        note = "描述问题后可复制或保存反馈信息；报告不包含 API Key 和你的代码。"
        if url:
            note += " 也可以打开 GitHub Issues，报告会自动复制到剪贴板。"
        else:
            note += " 当前未配置在线 Issues 地址，可把文件发给维护者。"
        layout.addWidget(label(note, "hint"))
        layout.addWidget(label("问题描述", "section"))
        text = QPlainTextEdit()
        text.setPlaceholderText("请描述遇到的问题、期望结果，以及如何复现…")
        text.setMinimumHeight(84)
        text.setMaximumHeight(120)
        layout.addWidget(text)
        layout.addWidget(label("反馈信息", "section"))
        report = QPlainTextEdit(readOnly=True)
        report.setObjectName("reading")
        layout.addWidget(report, 1)
        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        if url:
            issues = QPushButton("打开 GitHub Issues", objectName="submit")
            buttons.addWidget(issues)
        buttons.addStretch()
        copy = QPushButton("复制反馈信息")
        save = QPushButton("保存到桌面")
        close = QPushButton("关闭")
        buttons.addWidget(copy)
        buttons.addWidget(save)
        buttons.addWidget(close)
        layout.addLayout(buttons)

        def refresh():
            report.setPlainText(self.build_feedback_report(text.toPlainText()))

        text.textChanged.connect(refresh)
        refresh()

        def copy_report():
            QApplication.clipboard().setText(report.toPlainText())
            copy.setText("已复制")
            QTimer.singleShot(1500, lambda: copy.setText("复制反馈信息"))

        def save_report():
            folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation) or str(Path.home())
            directory = Path(folder)
            directory.mkdir(parents=True, exist_ok=True)
            target = directory / f"刷题台-问题反馈-{datetime.now():%Y%m%d-%H%M%S}.txt"
            try:
                target.write_text(report.toPlainText(), encoding="utf-8")
            except OSError as error:
                QMessageBox.warning(dialog, "保存失败", str(error))
                return
            QMessageBox.information(dialog, "已保存", f"反馈文件已保存到：\n{target}")

        def open_issue():
            QApplication.clipboard().setText(report.toPlainText())
            QDesktopServices.openUrl(QUrl(url))
            copy.setText("已复制到剪贴板")

        copy.clicked.connect(copy_report)
        save.clicked.connect(save_report)
        close.clicked.connect(dialog.accept)
        if url:
            issues.clicked.connect(open_issue)
        text.setFocus()
        dialog.exec()

    def closeEvent(self, event):
        if self.worker:
            self.closing = True
            self.worker.cancel.set()
            event.ignore()
            return
        self.save()
        super().closeEvent(event)


def run_self_test(report_path):
    """Headless packaging check: data files load and the local judge works."""
    import threading

    from judge import judge
    from practice import load_bank

    checks = []
    try:
        entries = json.loads(CONTENT.read_text(encoding="utf-8-sig"))
        bank = load_bank(Path(__file__).with_name("problems.json").read_text(encoding="utf-8-sig"))
        checks.append(("dictionary_entries", len(entries) == 25, str(len(entries))))
        missing_meta = [entry["id"] for entry in entries if not all(
            isinstance(entry.get(field), str) and entry.get(field) for field in ("category", "subcategory", "level"))]
        checks.append(("dictionary_categories", not missing_meta, "25 classified" if not missing_meta else ",".join(missing_meta)))
        ids = [row["id"] for row in bank]
        expected_ids = ["sort", "first", "distinct", "cses-1621-distinct-numbers"]
        checks.append(("problems", ids == expected_ids, ",".join(ids)))
        cases = [
            ("python",
             "import sys\nprint(len(set(sys.stdin.read().split()[1:])))\n",
             [{"input": "5\n2 3 2 2 3", "output": "2"}]),
            ("c",
             '#include <stdio.h>\nint main(void) { puts("OK"); return 0; }\n',
             [{"input": "", "output": "OK"}]),
            ("cpp",
             '#include <iostream>\nint main() { std::cout << "OK\\n"; return 0; }\n',
             [{"input": "", "output": "OK"}]),
        ]
        for language, code, examples in cases:
            title, detail, _ = judge(language, code, examples, True, threading.Event(), lambda _: None)
            checks.append(("judge_" + language, title.startswith("全部通过"), title))
    except Exception as error:
        checks.append(("exception", False, f"{type(error).__name__}: {error}"))
    report = [f"{name}: {'PASS' if passed else 'FAIL'} - {detail}" for name, passed, detail in checks]
    Path(report_path).write_text("\n".join(report) + "\n", encoding="utf-8")
    return 0 if checks and all(passed for _, passed, _ in checks) else 1


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        sys.exit(run_self_test(sys.argv[2]))
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    set_palette(app)
    app.setStyleSheet(STYLE)
    try:
        entries = json.loads(CONTENT.read_text(encoding="utf-8-sig"))
        window = Bench(entries)
    except (OSError, ValueError, KeyError, TypeError) as error:
        QMessageBox.critical(None, "无法打开词典", str(error))
        sys.exit(1)
    window.show()
    sys.exit(app.exec())
