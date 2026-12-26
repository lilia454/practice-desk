import json
import re
import threading
from pathlib import Path

from PySide6.QtCore import QDateTime, QThread, Signal
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QListWidgetItem, QMessageBox, QPlainTextEdit,
    QPushButton, QTabWidget, QVBoxLayout, QWidget,
)

from judge import JudgeError, judge
from design import icon


STARTERS = {
    "c": "#include <stdio.h>\n\nint main(void) {\n    // 从标准输入读数据，把答案输出到标准输出\n    return 0;\n}\n",
    "cpp": "#include <iostream>\n#include <vector>\n#include <algorithm>\n\nint main() {\n    // 从标准输入读数据，把答案输出到标准输出\n    return 0;\n}\n",
    "python": "# 从标准输入读数据，把答案输出到标准输出\n",
}


def load_bank(raw):
    rows = json.loads(raw)
    if not isinstance(rows, list) or not 1 <= len(rows) <= 500:
        raise ValueError("题库需要是包含 1～500 道题的 JSON 数组。")
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or not all(isinstance(row.get(k), str) and row[k].strip()
                                                for k in ("id", "title", "statement")):
            raise ValueError("每道题都需要 id、title 和 statement 文本。")
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", row["id"]) or row["id"] in seen:
            raise ValueError("题目 id 须唯一，限字母、数字、下划线和短横线。")
        seen.add(row["id"])
        for field in ("samples", "tests"):
            cases = row.get(field, [])
            if not isinstance(cases, list) or len(cases) > 200:
                raise ValueError("samples 和 tests 需要是测试数组，各自最多 200 项。")
            for case in cases:
                if not isinstance(case, dict) or not all(isinstance(case.get(k), str) for k in ("input", "output")):
                    raise ValueError("每个测试需要 input 和 output 字符串。")
            row[field] = cases
        if not row["samples"]:
            raise ValueError("每题至少需要一组公开样例。")
    return rows


class RunThread(QThread):
    progress = Signal(str)
    verdict = Signal(str, str, object)

    def __init__(self, language, code, cases, submit):
        super().__init__()
        self.args = (language, code, cases, submit)
        self.cancel = threading.Event()

    def run(self):
        try:
            result = judge(*self.args, self.cancel, self.progress.emit)
        except JudgeError as error:
            result = (str(error), "", None)
        except Exception as error:
            result = ("运行环境错误", str(error), None)
        self.verdict.emit(*result)


class Practice:
    def load_problems(self):
        self.builtin = load_bank(Path(__file__).with_name("problems.json").read_text(encoding="utf-8-sig"))
        raw = self.settings.value("importedBank", "")
        self.extra = load_bank(raw) if raw else []
        self.bank = {p["id"]: p for p in self.builtin}
        self.bank.update({"user-" + p["id"]: p for p in self.extra})
        self.pid = self.settings.value("currentProblem", "sort")
        if self.pid not in self.bank:
            self.pid = "sort"
        self.worker = None
        self.failed_input = None

    def draft_key(self):
        return f"exercise/{self.pid}/draft/{self.lang}"

    def read_draft(self):
        if self.pid == "sort" and not self.settings.contains(self.draft_key()):
            return self.settings.value(f"draft/{self.lang}", STARTERS[self.lang])
        return self.settings.value(self.draft_key(), STARTERS[self.lang])

    def make_picker(self, header):
        header.addWidget(QLabel("题目"))
        self.picker = QComboBox()
        self.fill_picker()
        header.addWidget(self.picker)

    def fill_picker(self):
        self.picker.blockSignals(True)
        self.navigation.blockSignals(True)
        self.navigation.clear()
        self.picker.clear()
        for key, row in self.bank.items():
            self.picker.addItem(("导入 · " if key.startswith("user-") else "") + row["title"], key)
            entry = QListWidgetItem(icon({"sort":"sort", "first":"search"}.get(key, "layers"), "#b1d1d6"), row["title"])
            entry.setToolTip(row["title"])
            self.navigation.addItem(entry)
        self.picker.setCurrentIndex(self.picker.findData(self.pid))
        self.navigation.setCurrentRow(self.picker.currentIndex())
        self.navigation.blockSignals(False)
        self.picker.blockSignals(False)

    def import_bank(self):
        path, _ = QFileDialog.getOpenFileName(self, "导入题库（当前导入题库将被替换）", "", "JSON 题库 (*.json)")
        if not path:
            return
        try:
            source = Path(path)
            if source.stat().st_size > 4 * 1024**2:
                raise ValueError("题库超过 4 MiB。")
            raw = source.read_text(encoding="utf-8-sig")
            rows = load_bank(raw)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "无法导入题库", str(error))
            return
        self.save()
        # Namespace imported exercises by content to keep unrelated drafts apart.
        import hashlib
        for row in rows:
            digest = hashlib.sha256(json.dumps([row['id'], row['statement']], ensure_ascii=False).encode()).hexdigest()[:20]
            row["id"] = digest
        self.extra = rows
        self.settings.setValue("importedBank", json.dumps(rows, ensure_ascii=False))
        self.bank = {p["id"]: p for p in self.builtin}
        self.bank.update({"user-" + p["id"]: p for p in rows})
        self.pid = "user-" + rows[0]["id"]
        self.fill_picker()
        self.restore_task()

    def switch_problem(self):
        self.save()
        self.pid = self.picker.currentData()
        self.restore_task()

    def make_workbench(self, main):
        self.desk = QTabWidget()
        self.desk.addTab(self.editor, "代码")
        self.history = QPlainTextEdit(readOnly=True)
        self.history.setObjectName("reading")
        self.desk.addTab(self.history, "提交记录")
        main.addWidget(self.desk, 5)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(self.language)
        row.addStretch()
        self.run_button = QPushButton(icon("play","#b7d7f4",16), "运行")
        self.run_button.setShortcut("Ctrl+Return")
        self.run_button.setToolTip("用下方输入运行 · Ctrl+Enter")
        self.run_button.clicked.connect(lambda: self.launch(False))
        self.submit_button = QPushButton(icon("check","#ffffff",16), "提交判题", objectName="submit")
        self.submit_button.setShortcut("Ctrl+Shift+Return")
        self.submit_button.setToolTip("运行题库全部测试 · Ctrl+Shift+Enter")
        self.submit_button.clicked.connect(lambda: self.launch(True))
        self.stop_button = QPushButton("停止")
        self.stop_button.clicked.connect(lambda: self.worker and self.worker.cancel.set())
        self.stop_button.hide()
        self.replay = QPushButton("用失败输入重跑")
        self.replay.clicked.connect(self.replay_case)
        self.replay.hide()
        row.addWidget(self.replay)
        for button in (self.stop_button, self.run_button, self.submit_button):
            row.addWidget(button)
        main.addLayout(row)
        io = QHBoxLayout()
        io.setSpacing(8)
        self.stdin = QPlainTextEdit()
        self.stdin.setPlaceholderText("输入数据，然后点「运行」")
        self.result = QPlainTextEdit(readOnly=True)
        self.result.setPlaceholderText("运行或提交后，结果会显示在这里。")
        self.result_title = QLabel("结果")
        for title, field, stretch in ((QLabel("自定义输入"), self.stdin, 1), (self.result_title, self.result, 2)):
            card = QFrame(objectName="ioCard")
            column = QVBoxLayout(card)
            column.setContentsMargins(11,8,11,7)
            title.setObjectName("ioTitle")
            field.setObjectName("console")
            column.addWidget(title)
            column.addWidget(field)
            io.addWidget(card, stretch)
        main.addLayout(io, 2)

    def restore_task(self):
        row = self.bank[self.pid]
        self.settings.setValue("currentProblem", self.pid)
        self.title.setText(row["title"])
        self.editor.colors.set_language(self.lang)
        self.summary.setText(row["statement"].splitlines()[0])
        samples = "\n\n".join(f"样例 {i}\n输入\n{c['input']}\n输出\n{c['output']}" for i, c in enumerate(row["samples"], 1))
        self.statement.setPlainText(row["title"] + "\n\n" + row["statement"] + "\n\n" + samples)
        self.statement.verticalScrollBar().setValue(0)
        self.stdin.setPlainText(self.settings.value("input/" + self.pid, row["samples"][0]["input"]))
        self.editor.blockSignals(True)
        self.editor.setPlainText(self.read_draft())
        self.editor.blockSignals(False)
        self.failed_input = None
        self.replay.hide()
        self.result.clear()
        self.result_title.setText("结果")
        self.refresh_history()

    def refresh_history(self):
        entries = json.loads(self.settings.value("history/" + self.pid, "[]"))
        self.history.setPlainText("\n\n".join(entries) or "本题还没有提交记录。")

    def launch(self, submit):
        if self.worker:
            return
        self.save()
        row = self.bank[self.pid]
        cases = row["samples"] + row["tests"] if submit else [{"input":self.stdin.toPlainText()}]
        self.is_submission = submit
        self.failed_input = None
        self.replay.hide()
        self.result.clear()
        self.result_title.setText("准备运行…")
        self.worker = RunThread(self.lang, self.editor.toPlainText(), cases, submit)
        self.worker.progress.connect(self.result_title.setText)
        self.worker.verdict.connect(self.accept_verdict)
        self.worker.finished.connect(self.finish_run)
        self.set_running(True)
        self.worker.start()

    def set_running(self, busy):
        for control in (self.run_button, self.submit_button, self.language, self.navigation, self.picker, self.import_action):
            control.setEnabled(not busy)
        self.editor.setReadOnly(busy)
        self.stop_button.setVisible(busy)

    def accept_verdict(self, title, detail, failure):
        if self.is_submission and not self.bank[self.pid]["tests"] and title.startswith("全部通过"):
            title = title.replace("全部通过", "仅样例通过")
            detail = "此题只提供了公开样例。"
        self.result_title.setText(title)
        self.result.setPlainText(detail)
        self.failed_input = failure
        self.replay.setVisible(failure is not None)
        if self.is_submission:
            key = "history/" + self.pid
            timestamp = QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")
            entries = json.loads(self.settings.value(key, "[]"))
            entries.insert(0, f"{timestamp}    {self.language.currentText()}    {title}\n{detail[:1500]}")
            self.settings.setValue(key, json.dumps(entries[:30], ensure_ascii=False))
            self.settings.sync()
            self.refresh_history()

    def finish_run(self):
        self.worker.deleteLater()
        self.worker = None
        self.set_running(False)
        if getattr(self, "closing", False):
            self.close()

    def replay_case(self):
        if self.failed_input is not None:
            self.stdin.setPlainText(self.failed_input)
            self.launch(False)
