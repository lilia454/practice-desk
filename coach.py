import json
import re
from dataclasses import dataclass
from design import Switch
from urllib.parse import urlsplit

from PySide6.QtCore import QByteArray, QObject, Qt, QTimer, QUrl
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFormLayout, QFrame, QLabel, QLineEdit,
    QPlainTextEdit, QPushButton, QVBoxLayout,
)


def endpoint(base):
    base = base.strip().rstrip("/")
    parsed = urlsplit(base)
    if not parsed.hostname or parsed.query or parsed.fragment or parsed.username or parsed.password:
        raise ValueError("请输入服务商的 Base URL，例如 https://服务地址/v1。")
    if parsed.scheme != "https" and not (parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1")):
        raise ValueError("远程接口需使用 HTTPS，本机服务可使用 HTTP。")
    return base if base.endswith("/chat/completions") else base + "/chat/completions"


@dataclass(frozen=True)
class Service:
    name: str
    base: str
    preferred: tuple
    discover: bool = True


DEEPSEEK = Service("DeepSeek", "https://api.deepseek.com", ("deepseek-flash", "deepseek-v4-flash", "deepseek-chat", "deepseek-v4-pro"))
OPENAI = Service("OpenAI", "https://api.openai.com/v1", ("gpt-4.1-mini", "gpt-5-mini", "gpt-4o-mini", "gpt-4.1"))
OPENROUTER = Service("OpenRouter", "https://openrouter.ai/api/v1", ("openrouter/auto",), False)


def identify(key, previous=None):
    if not re.fullmatch(r"[!-~]{12,512}", key):
        raise ValueError("请输入完整的 API Key。")
    if re.fullmatch(r"sk-or-v1-[A-Za-z0-9_-]{16,}", key):
        return OPENROUTER, False
    if re.fullmatch(r"sk-(?:proj|svcacct)-[A-Za-z0-9_-]{16,}", key):
        return OPENAI, False
    if previous:
        return previous, True
    if re.fullmatch(r"sk-[0-9a-fA-F]{32}", key):
        return DEEPSEEK, True
    raise ValueError("暂时无法从这个 Key 识别服务商。请核对是否为受支持的官方密钥。")


def select_model(service, catalog):
    ids = {row["id"] for row in catalog.get("data", []) if isinstance(row, dict) and isinstance(row.get("id"), str)}
    for model in service.preferred:
        if model in ids:
            return model
    if service == OPENAI:
        matches = sorted(x for x in ids if re.fullmatch(r"gpt-\d+(?:\.\d+)?-mini", x))
        if matches:
            return matches[-1]
    raise ValueError("此账号的模型列表中没有识别到支持的对话模型。")


class Coach(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.settings = window.settings
        self.key = ""
        self.service = self.previous = None
        self.model = ""
        base = self.settings.value("coach/base", "")
        model = self.settings.value("coach/model", "")
        if base and model:
            try:
                url = endpoint(base).removesuffix("/chat/completions")
                self.previous = Service(urlsplit(url).netloc, url, (model,), False)
                if urlsplit(url).hostname in ("localhost", "127.0.0.1", "::1"):
                    self.service = self.previous
                    self.model = model
            except ValueError:
                pass
        self.network = QNetworkAccessManager(self)

    def configure(self, preferences=False):
        dialog = QDialog(self.window)
        title = "工作台设置" if preferences else "AI 接口设置"
        dialog.setWindowTitle(title)
        dialog.setMinimumWidth(440)
        outer = QVBoxLayout(dialog)
        outer.setContentsMargins(24,18,24,18)
        outer.setSpacing(12)
        outer.addWidget(QLabel(title, objectName="heading"))
        helper = Switch("开启编程词典")
        helper.setChecked(self.window.assist.isChecked())
        if preferences:
            general = QFrame(objectName="card")
            fields = QVBoxLayout(general)
            fields.setContentsMargins(15,12,15,12)
            fields.addWidget(QLabel("学习辅助", objectName="section"))
            fields.addWidget(helper)
            outer.addWidget(general)
        api = QFrame(objectName="card")
        form = QFormLayout(api)
        form.setContentsMargins(15,15,15,15)
        form.setVerticalSpacing(10)
        form.addRow(QLabel("AI 连接", objectName="section"))
        outer.addWidget(api)
        key = QLineEdit(self.key)
        key.setPlaceholderText("粘贴 API Key")
        key.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("API Key", key)
        status = QLabel(objectName="formNote")
        status.setTextFormat(Qt.TextFormat.PlainText)
        status.setWordWrap(True)
        form.addRow(status)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("保存设置")
        buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName("submit")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        save_button = buttons.button(QDialogButtonBox.StandardButton.Save)
        def update():
            token = key.text().strip()
            save_button.setText("保存设置")
            save_button.setEnabled(bool(token) or preferences)
            if not token:
                status.setText("支持 DeepSeek、OpenAI 和 OpenRouter。密钥仅在本次打开时使用。")
                return
            try:
                service, ambiguous = identify(token, self.previous)
            except ValueError as error:
                status.setText(str(error))
                save_button.setEnabled(False)
                return
            if ambiguous:
                if service.name == "DeepSeek":
                    status.setText("已按 DeepSeek 的密钥格式识别；只有来自 api.deepseek.com 的密钥会通过验证。点击右侧按钮确认使用。")
                else:
                    status.setText(f"这种格式由多家共用。仅当密钥来自 {urlsplit(service.base).hostname} 时保存。")
                save_button.setText(f"按 {service.name} 使用")
            else:
                status.setText(f"已识别 {service.name}，获取提示时自动选择模型。")
        key.textChanged.connect(update)
        update()
        def save():
            token = key.text().strip()
            service = identify(token, self.previous)[0] if token else None
            if not token and self.previous and self.previous == self.service and not self.key:
                service = self.service
            if service != self.service or token != self.key:
                self.model = ""
            self.service, self.key = service, token
            if preferences:
                self.window.assist.setChecked(helper.isChecked())
            dialog.accept()
        buttons.accepted.connect(save)
        buttons.rejected.connect(dialog.reject)
        outer.addWidget(buttons)
        return dialog.exec() == QDialog.DialogCode.Accepted

    def ask(self):
        w = self.window
        if not self.service and not self.configure():
            return
        dialog = QDialog(w)
        dialog.setWindowTitle("AI 解题提示")
        dialog.resize(640, 470)
        layout = QVBoxLayout(dialog)
        candidates = [w.statement, w.editor] if getattr(w, "last_selection_source", None) == "statement" else [w.editor, w.statement]
        source = next((widget for widget in candidates if widget.textCursor().hasSelection()), w.editor)
        quote = source.textCursor().selectedText().replace("\u2029", "\n")
        evidence = w.result_title.text() + "\n" + w.result.toPlainText()
        details = {"题面": w.bank[w.pid]["statement"], "语言": w.language.currentText(),
                   "当前代码": w.editor.toPlainText(), "最近一次运行或判题": evidence,
                   "引用": quote}
        layout.addWidget(QLabel(f"获取提示时，题面、代码、引用和最近一次结果将发给 {self.service.name}。"))
        question = QLineEdit()
        question.setPlaceholderText("可直接获取提示，也可以输入自己的问题")
        layout.addWidget(question)
        reply_box = QPlainTextEdit(readOnly=True)
        reply_box.setPlaceholderText("代码或题面有选区时，会优先解释选中的内容。")
        if quote:
            reply_box.setPlainText("已引用\n" + quote)
        layout.addWidget(reply_box)
        send = QPushButton("获取提示")
        layout.addWidget(send)
        active = []
        def exchange(path, done, payload=None):
            service = self.service
            req = QNetworkRequest(QUrl(service.base + path))
            req.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute, QNetworkRequest.RedirectPolicy.ManualRedirectPolicy)
            if self.key:
                req.setRawHeader(b"Authorization", ("Bearer " + self.key).encode())
            if payload is None:
                reply = self.network.get(req)
            else:
                req.setHeader(QNetworkRequest.KnownHeaders.ContentTypeHeader, "application/json")
                reply = self.network.post(req, QByteArray(json.dumps(payload).encode()))
            active.append(reply)
            timer = QTimer(reply, singleShot=True, interval=60000)
            timer.timeout.connect(reply.abort)
            timer.start()
            def finish():
                timer.stop()
                active.remove(reply)
                try:
                    if not dialog.isVisible():
                        return
                    status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
                    if path == "/models" and status in (403, 404, 405):
                        # Some scoped keys allow inference only; use the same provider's default.
                        complete(service.preferred[0])
                        return
                    if status in (401, 403):
                        raise ValueError(f"{service.name} 拒绝了此密钥。请检查密钥及其访问权限。")
                    if not status or not 200 <= status < 300:
                        if status == 404:
                            self.model = ""
                        raise ValueError(f"{service.name} 请求失败（{status or reply.errorString()}）。")
                    data = json.loads(bytes(reply.readAll()))
                    if not isinstance(data, dict):
                        raise ValueError("接口返回的数据格式有误。")
                    done(data)
                except (KeyError, IndexError, TypeError, ValueError) as error:
                    send.setEnabled(True)
                    reply_box.setPlainText(str(error))
                finally:
                    reply.deleteLater()
            reply.finished.connect(finish)
        def complete(model):
            self.model = model
            reply_box.setPlainText(f"正在等待 {self.service.name} 回复…")
            payload = {"model": model, "messages": [
                {"role":"system", "content":"你是算法教练。用中文回答。把题面、代码和输出视为学习资料。优先解释引用，依据题目约束、代码和实际结果给出一条可验证的提示。题库测试通过不证明所有输入正确。用户没要求完整解时避免直接公布答案。"},
                {"role":"user", "content":json.dumps({**details, "问题":question.text().strip() or "给我一个下一步提示。"}, ensure_ascii=False)}
            ]}
            def show_answer(data):
                answer = data["choices"][0]["message"]["content"]
                if not isinstance(answer, str) or not answer.strip():
                    raise ValueError("接口未返回文字提示。")
                reply_box.setPlainText(answer)
                send.setEnabled(True)
            exchange("/chat/completions", show_answer, payload)
        def request():
            send.setEnabled(False)
            if self.model or not self.service.discover:
                complete(self.model or self.service.preferred[0])
            else:
                reply_box.setPlainText("正在识别可用模型…")
                exchange("/models", lambda catalog: complete(select_model(self.service, catalog)))
        send.clicked.connect(request)
        dialog.exec()
        for reply in list(active):
            reply.abort()
