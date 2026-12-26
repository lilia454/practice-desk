import json
import sys
from pathlib import Path
from practice import Practice
from coach import Coach
from design import CodeEditor, STYLE, icon, set_palette

from PySide6.QtCore import QSettings, Qt, QTimer, QSize
from PySide6.QtGui import QAction, QFont, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QPushButton,
    QScrollArea, QSplitter, QTabWidget, QToolButton, QVBoxLayout, QWidget,
)


LANGUAGES = {"C++": "cpp", "C": "c", "Python": "python"}
CONTENT = Path(__file__).with_name("dictionary.json")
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


class Bench(QMainWindow, Practice):
    def __init__(self, entries):
        super().__init__()
        self.entries = entries
        self.settings = QSettings("AlgorithmStudy", "PracticeDesk")
        self.load_problems()
        self.coach = Coach(self)
        self.lang = self.settings.value("language", "cpp")
        if self.lang not in LANGUAGES.values():
            self.lang = "cpp"
        self.setWindowTitle("习算法 · 本地判题工作台")
        self.resize(1200, 770)
        self.setMinimumSize(780, 560)
        self.setWindowIcon(icon("code", "#1a706e", 32))
        base = QWidget(objectName="base")
        self.setCentralWidget(base)
        frame = QHBoxLayout(base)
        frame.setContentsMargins(0, 0, 0, 0)
        frame.setSpacing(0)
        self.rail = QFrame(objectName="rail")
        self.rail.setFixedWidth(208)
        rail = QVBoxLayout(self.rail)
        rail.setContentsMargins(14, 24, 14, 18)
        rail.setSpacing(8)
        brand = QHBoxLayout()
        mark = QLabel(objectName="brandMark")
        mark.setFixedSize(36, 36)
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mark.setPixmap(icon("code", "#194d44").pixmap(QSize(24, 24)))
        brand.addWidget(mark)
        brand.addWidget(label("习算法", "brand"))
        brand.addStretch()
        rail.addLayout(brand)
        rail.addSpacing(25)
        rail.addWidget(label("练习题库", "railTitle"))
        self.navigation = QListWidget(objectName="navigation")
        self.navigation.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.navigation.setTextElideMode(Qt.TextElideMode.ElideRight)
        rail.addWidget(self.navigation, 1)
        self.import_action = QAction("导入 JSON 题库…", self)
        self.import_action.triggered.connect(self.import_bank)
        self.assist = QAction("启用学习辅助词典", self, checkable=True)
        self.assist.setChecked(self.settings.value("dictionary", False, type=bool))
        for title, glyph, action in (("导入题库", "import", self.import_action.trigger),
                                    ("设置", "settings", self.preferences)):
            btn = QPushButton(icon(glyph), title, objectName="railAction")
            btn.clicked.connect(action)
            rail.addWidget(btn)
            if glyph == "import":
                self.import_action.changed.connect(lambda button=btn: button.setEnabled(self.import_action.isEnabled()))
        frame.addWidget(self.rail)
        surface = QWidget()
        page = QVBoxLayout(surface)
        page.setContentsMargins(20, 15, 20, 14)
        page.setSpacing(10)
        frame.addWidget(surface, 1)
        self.compact = QWidget()
        compact_row = QHBoxLayout(self.compact)
        compact_row.setContentsMargins(0, 0, 0, 0)
        self.make_picker(compact_row)
        compact_row.addStretch()
        compact_import = QPushButton("导入题库")
        compact_import.clicked.connect(self.import_action.trigger)
        self.import_action.changed.connect(lambda: compact_import.setEnabled(self.import_action.isEnabled()))
        compact_row.addWidget(compact_import)
        compact_settings = QPushButton("设置")
        compact_settings.clicked.connect(self.preferences)
        compact_row.addWidget(compact_settings)
        page.addWidget(self.compact)
        self.title = label("", "heading")
        page.addWidget(self.title)
        self.summary = label("", "summary")
        page.addWidget(self.summary)
        self.split = QSplitter()
        page.addWidget(self.split, 1)
        left = QFrame(objectName="card")
        main = QVBoxLayout(left)
        main.setContentsMargins(13, 9, 13, 12)
        main.setSpacing(9)
        self.language = QComboBox()
        for title, key in LANGUAGES.items():
            self.language.addItem(title, key)
        self.language.setCurrentIndex(self.language.findData(self.lang))
        self.editor = CodeEditor()
        self.editor.setFont(MONO)
        self.editor.setPlaceholderText("写一个从标准输入读取数据的完整程序…")
        self.editor.setTabStopDistance(36)
        self.editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.make_workbench(main)
        footer = QHBoxLayout()
        self.status = label("草稿保存在本机", "hint")
        footer.addWidget(self.status)
        footer.addStretch()
        ask = QPushButton(icon("spark", "#69548f"), "AI 提示", objectName="coach")
        ask.clicked.connect(self.coach.ask)
        footer.addWidget(ask)
        self.lookup = QPushButton("查词典")
        self.lookup.clicked.connect(self.lookup_selection)
        footer.addWidget(self.lookup)
        main.addLayout(footer)
        self.split.addWidget(left)

        self.panel = QFrame(objectName="card")
        side = QVBoxLayout(self.panel)
        side.setContentsMargins(17, 18, 17, 14)
        side.addWidget(label("编程词典", "heading"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜写法、函数名，或“从小到大排”")
        self.search.setClearButtonEnabled(True)
        side.addWidget(self.search)
        self.listing = QListWidget()
        self.listing.setMaximumHeight(110)
        side.addWidget(self.listing)
        self.tabs = QTabWidget()
        info = QScrollArea()
        info.setWidgetResizable(True)
        self.description = label("")
        self.description.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.description.setMargin(10)
        info.setWidget(self.description)
        self.tabs.addTab(info, "要点与用法")
        code_page = QWidget()
        code_layout = QVBoxLayout(code_page)
        self.example = QPlainTextEdit(readOnly=True)
        self.example.setFont(MONO)
        code_layout.addWidget(self.example)
        self.copy = QPushButton("复制当前语言的示例")
        self.copy.clicked.connect(lambda: QApplication.clipboard().setText(self.example.toPlainText()))
        code_layout.addWidget(self.copy)
        self.tabs.addTab(code_page, "经典写法")
        self.trace = QPlainTextEdit(readOnly=True)
        self.tabs.addTab(self.trace, "走一趟")
        side.addWidget(self.tabs, 1)
        self.split.addWidget(self.panel)
        self.split.setSizes([630, 440])
        self.split.setChildrenCollapsible(False)
        self.timer = QTimer(self, singleShot=True, interval=350)
        self.timer.timeout.connect(self.save)
        self.editor.textChanged.connect(self.dirty)
        self.language.currentIndexChanged.connect(self.switch_language)
        self.search.textChanged.connect(self.filter_entries)
        self.listing.currentRowChanged.connect(self.render)
        self.assist.toggled.connect(self.toggle_dictionary)
        shortcut = QAction("查词典", self)
        shortcut.setShortcut(QKeySequence("Ctrl+Shift+D"))
        shortcut.triggered.connect(self.lookup_selection)
        self.addAction(shortcut)
        self.toggle_dictionary(self.assist.isChecked())
        self.filter_entries()
        self.restore_task()
        self.picker.currentIndexChanged.connect(self.switch_problem)
        self.navigation.currentRowChanged.connect(self.picker.setCurrentIndex)
        self.picker.currentIndexChanged.connect(self.navigation.setCurrentRow)

    def preferences(self):
        self.coach.configure(preferences=True)

    def fit_navigation(self):
        wide = self.width() >= (1310 if self.assist.isChecked() else 990)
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
        self.panel.setVisible(enabled)
        self.lookup.setVisible(enabled)
        self.fit_navigation()

    def lookup_selection(self):
        if not self.assist.isChecked():
            return
        selected = self.editor.textCursor().selectedText().strip()
        if selected:
            self.search.setText(selected)
        self.search.setFocus()
        self.search.selectAll()

    def filter_entries(self):
        term = self.search.text().strip().casefold()
        old = self.listing.currentItem()
        old_title = old.text() if old else ""
        self.listing.clear()
        self.filtered = []
        for entry in self.entries:
            words = [entry["title"], *entry["aliases"], entry["examples"][self.lang]["code"]]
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
            self.description.setText("没有找到词条。可以试试“冒泡”“希尔”或“排序”。")
            self.example.clear()
            self.trace.clear()
            self.copy.setEnabled(False)
            self.tabs.setCurrentIndex(0)
            self.tabs.setTabEnabled(2, False)
            return
        entry = self.filtered[row]
        sample = entry["examples"][self.lang]
        self.description.setText(sample["usage"] + "\n\n" + entry["explanation"])
        self.example.setPlainText(sample["code"])
        self.copy.setEnabled(True)
        self.trace.setPlainText(walkthrough_text(entry.get("walkthrough", [])))
        self.tabs.setTabEnabled(2, bool(entry.get("walkthrough")))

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
