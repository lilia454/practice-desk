import re
from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor, QFont, QIcon, QPainter, QPainterPath, QPalette, QPen, QPixmap,
    QSyntaxHighlighter, QTextCharFormat, QTextFormat,
)
from PySide6.QtWidgets import QCheckBox, QPlainTextEdit, QTextEdit, QWidget


def icon(name, color="#a6b9d1", size=22):
    shapes = {
        "code": [[(8,6),(3,12),(8,18)],[(16,6),(21,12),(16,18)],[(14,4),(10,20)]],
        "sort": [[(3,6),(20,6)],[(3,12),(15,12)],[(3,18),(10,18)]],
        "search": [[(15,15),(21,21)]],
        "layers": [[(3,8),(12,3),(21,8),(12,13),(3,8)],[(3,13),(12,18),(21,13)],[(3,17),(12,22),(21,17)]],
        "import": [[(12,3),(12,15)],[(8,11),(12,15),(16,11)],[(4,15),(4,20),(20,20),(20,15)]],
        "settings": [[(3,7),(8,7)],[(12,7),(21,7)],[(3,17),(13,17)],[(17,17),(21,17)]],
        "play": [[(7,4),(20,12),(7,20),(7,4)]],
        "check": [[(3,12),(9,18),(21,5)]],
        "spark": [[(12,3),(14.6,9.4),(21,12),(14.6,14.6),(12,21),(9.4,14.6),(3,12),(9.4,9.4),(12,3)]],
        "feedback": [[(4,5),(20,5),(20,16),(10,16),(6,21),(6,16),(4,16),(4,5)]],
    }
    pix = QPixmap(size * 2, size * 2)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size * 2 / 24, size * 2 / 24)
    painter.setPen(QPen(QColor(color), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    for points in shapes[name]:
        path = QPainterPath(QPointF(*points[0]))
        for point in points[1:]:
            path.lineTo(QPointF(*point))
        painter.drawPath(path)
    if name == "search":
        painter.drawEllipse(QRectF(3,3,13,13))
    if name == "settings":
        for x,y in ((8,5),(13,15)):
            painter.drawEllipse(QRectF(x,y,4,4))
    painter.end()
    pix.setDevicePixelRatio(2)
    return QIcon(pix)


def set_palette(app):
    palette = QPalette()
    for name, value in {
        "Window":"#0a1018", "WindowText":"#dce7f3", "Base":"#0e1723", "AlternateBase":"#132132",
        "Text":"#dce7f3", "Button":"#142233", "ButtonText":"#d6e2ef",
        "Highlight":"#1f6f69", "HighlightedText":"#ffffff", "PlaceholderText":"#6d8299",
        "ToolTipBase":"#1b2a3c", "ToolTipText":"#e6eef8", "Link":"#6fc8ff",
        "BrightText":"#ffffff",
    }.items():
        palette.setColor(getattr(QPalette.ColorRole, name), QColor(value))
    app.setPalette(palette)


class CodeColors(QSyntaxHighlighter):
    keywords = {
        "c": "int char double float long short unsigned signed void const static struct enum typedef size_t if else while do for return switch case break continue sizeof",
        "cpp": "int char double float long short unsigned signed void const constexpr static auto bool class struct template typename using namespace std vector string if else while do for return switch case break continue sizeof new delete true false nullptr",
        "python": "def class return if elif else for while in import from as with try except finally raise pass break continue and or not is True False None lambda yield async await",
    }
    def __init__(self, doc):
        super().__init__(doc)
        self.formats = {}
        for key, color in {"comment":"#70859d", "string":"#a8dfa8", "keyword":"#c7a7ff", "number":"#ffbe86", "directive":"#82d2eb", "call":"#86c5ff"}.items():
            fmt = QTextCharFormat()
            fmt.setForeground(QColor(color))
            self.formats[key] = fmt
        self.set_language("cpp")

    def set_language(self, lang):
        self.lang = lang
        comment = r"\#.*" if lang == "python" else r"//.*|/\*.*?(?:\*/|$)"
        names = "|".join(self.keywords[lang].split())
        self.tokens = re.compile(
            r"(?P<string>\"(?:\\.|[^\"\\])*(?:\"|$)|'(?:\\.|[^'\\])*(?:'|$))"
            + f"|(?P<comment>{comment})" + (r"|(?P<directive>\#\s*\w+)" if lang != "python" else "")
            + rf"|(?P<keyword>\b(?:{names})\b)|(?P<number>\b\d+(?:\.\d+)?\b)|(?P<call>\b[A-Za-z_]\w*(?=\s*\())")
        self.rehighlight()

    def highlightBlock(self, text):
        # Qt text offsets are UTF-16 code units.
        offset = previous = 0
        for m in self.tokens.finditer(text):
            start = offset + len(text[previous:m.start()].encode("utf-16-le")) // 2
            length = len(m.group().encode("utf-16-le")) // 2
            self.setFormat(start, length, self.formats[m.lastgroup])
            previous, offset = m.end(), start + length


class Switch(QCheckBox):
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        center = self.height() / 2
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#2bbfa5" if self.isChecked() else "#4e6279"))
        painter.drawRoundedRect(QRectF(2, center-9, 36, 18), 9, 9)
        painter.setBrush(QColor("#f5fbff"))
        painter.drawEllipse(QRectF(22 if self.isChecked() else 5, center-6.5, 13, 13))
        painter.setPen(QColor("#d5e2ef"))
        painter.drawText(self.rect().adjusted(49,0,0,0), Qt.AlignmentFlag.AlignVCenter, self.text())
        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#5ab0ff"), 1, Qt.PenStyle.DotLine))
            painter.drawRoundedRect(self.rect().adjusted(0,0,-1,-1),4,4)
        painter.end()

    def sizeHint(self):
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 55, 30)

    def hitButton(self, pos):
        return self.rect().contains(pos)


class Gutter(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor

    def paintEvent(self, event):
        editor = self.editor
        p = QPainter(self)
        p.fillRect(event.rect(), QColor("#0c1520"))
        p.setFont(editor.font())
        block = editor.firstVisibleBlock()
        while block.isValid():
            top = round(editor.blockBoundingGeometry(block).translated(editor.contentOffset()).top())
            if top > event.rect().bottom():
                break
            height = round(editor.blockBoundingRect(block).height())
            if block.isVisible() and top + height >= event.rect().top():
                p.setPen(QColor("#d3e2f2" if block == editor.textCursor().block() else "#7388a0"))
                p.drawText(0, top, self.width()-10, editor.fontMetrics().height(), Qt.AlignmentFlag.AlignRight, str(block.blockNumber()+1))
            block = block.next()
        p.end()


class CodeEditor(QPlainTextEdit):
    def __init__(self):
        super().__init__()
        self.setObjectName("codeEditor")
        self.gutter = Gutter(self)
        self.document().setDocumentMargin(8)
        self.colors = CodeColors(self.document())
        self.current_line_format = QTextCharFormat()
        self.current_line_format.setBackground(QColor("#152538"))
        self.current_line_format.setProperty(QTextFormat.Property.FullWidthSelection, True)
        self.blockCountChanged.connect(self.update_gutter)
        self.updateRequest.connect(self.update_gutter)
        self.cursorPositionChanged.connect(self.gutter.update)
        self.cursorPositionChanged.connect(self.highlight_current_line)
        self.update_gutter()
        self.highlight_current_line()

    def highlight_current_line(self):
        if self.isReadOnly():
            self.setExtraSelections([])
            return
        selection = QTextEdit.ExtraSelection()
        selection.format = self.current_line_format
        selection.cursor = self.textCursor()
        selection.cursor.clearSelection()
        self.setExtraSelections([selection])

    def update_gutter(self, *_):
        width = 17 + max(2, len(str(self.blockCount()))) * self.fontMetrics().horizontalAdvance("9")
        if self.viewportMargins().left() != width:
            self.setViewportMargins(width,0,0,0)
        rect = self.contentsRect()
        self.gutter.setGeometry(QRect(rect.left(), rect.top(), width, rect.height()))
        self.gutter.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_gutter()


STYLE = """
* {outline: 0;}
QWidget {font-family:'Microsoft YaHei UI','Segoe UI';font-size:14px;color:#d5e1ef;}
QMainWindow,QWidget#base,QDialog,QMessageBox {background:#0a1018;}
QFrame#topbar {background:#0b121c;border:0;border-bottom:1px solid #1a2838;}
QLabel#brandMark {background:#5fe2c4;border-radius:8px;}
QLabel#appBrand {color:#f2f8ff;font-size:19px;font-weight:700;}
QLabel#appSub {color:#7c93ab;font-size:11px;}
QPushButton#topAction {background:transparent;border:1px solid transparent;color:#a9bdd4;padding:7px 10px;border-radius:6px;}
QPushButton#topAction:hover {background:#152335;border-color:#22354a;color:#e5f0fb;}
QPushButton#topAction:pressed {background:#0e1a29;}
QPushButton#topAction:disabled {color:#4f6378;}
QFrame#rail {background:#0b131e;border:0;border-right:1px solid #172536;}
QLabel#brand {color:#f2f8ff;font-size:23px;font-weight:700;}
QLabel#railTitle {font-size:12px;color:#8aa1ba;font-weight:600;}
QLabel#railCount {font-size:11px;color:#5e748c;}
QListWidget#navigation {background:transparent;border:0;outline:0;padding:0;color:#c8d7e8;}
QListWidget#navigation::item {border-radius:7px;padding:10px 7px;margin:2px 0;color:#b9cbe0;}
QListWidget#navigation::item:hover {background:#132334;color:#e1eefb;}
QListWidget#navigation::item:selected {color:#e4fff8;background:#14333b;border-left:3px solid #5ce0c3;padding-left:5px;}
QFrame#card {background:#111b28;border:1px solid #203146;border-radius:11px;}
QFrame#ioCard {background:#0c1622;border:1px solid #1c2c3f;border-radius:8px;}
QLabel#heading {font-size:22px;font-weight:700;color:#eef6ff;}
QLabel#summary {color:#8ea4bc;font-size:13px;}
QLabel#section,QLabel#ioTitle {font-weight:600;color:#b3c5d9;font-size:12px;}
QLabel#ioTitle {padding:1px 0;}
QLabel#hint {color:#71869d;font-size:12px;}
QLabel#meta {color:#69d9c3;font-size:12px;font-weight:600;padding:1px 0;}
QLabel#dictText {color:#c9d8e8;font-size:14px;}
QLabel#formNote {color:#8ea4bc;}
QPushButton,QToolButton,QComboBox {background:#142233;border:1px solid #2a3c52;border-radius:6px;padding:6px 12px;color:#d6e2ef;}
QPushButton:hover,QToolButton:hover,QComboBox:hover {background:#1b2e43;border-color:#3b5470;}
QPushButton:pressed {background:#0f1c2c;}
QPushButton:focus,QToolButton:focus,QComboBox:focus,QLineEdit:focus,QPlainTextEdit:focus {border:1px solid #4d9adf;}
QPushButton:disabled,QPushButton#submit:disabled {background:#101c2a;color:#5f7389;border-color:#1d2d3f;}
QPushButton#submit {background:#198d7b;border:1px solid #20a38e;color:#f3fffc;font-weight:600;padding:7px 17px;}
QPushButton#submit:hover {background:#20a18c;border-color:#2dc0a6;}
QPushButton#coach {background:#2a2344;color:#d8cbff;border-color:#4b3f70;}
QPushButton#coach:hover {background:#352c54;border-color:#6656a0;}
QPushButton#linkButton {background:transparent;border:0;color:#67c9ff;padding:4px 2px;text-align:left;}
QPushButton#linkButton:hover {color:#a7e0ff;text-decoration:underline;background:transparent;}
QComboBox {padding-right:22px;}
QComboBox::drop-down {width:20px;border:0;background:transparent;}
QComboBox QAbstractItemView,QMenu {background:#101d2c;color:#d9e6f3;border:1px solid #2b3f56;padding:5px;selection-background-color:#1b4651;selection-color:#ebfffb;}
QMenu::item {padding:7px 18px;border-radius:4px;}
QMenu::item:selected {background:#1b4651;color:#ebfffb;}
QLineEdit,QPlainTextEdit,QListWidget,QScrollArea {background:#0e1825;color:#d9e5f2;border:1px solid #24364b;border-radius:7px;padding:6px;selection-background-color:#235d68;selection-color:#ffffff;}
QScrollArea {background:transparent;border:0;}
QPlainTextEdit#codeEditor {font-family:'Cascadia Mono','Consolas','Microsoft YaHei UI';font-size:14px;background:#0c1520;color:#e4edf8;border:1px solid #1f3145;border-radius:8px;padding:0;}
QPlainTextEdit#console {font-family:'Cascadia Mono','Microsoft YaHei UI';background:#0c1520;border:0;padding:2px;color:#cbd9e8;}
QPlainTextEdit#reading {background:#0c1724;color:#cddcec;border:1px solid #1d2e41;border-radius:8px;padding:10px;}
QPlainTextEdit#exampleCode {font-family:'Cascadia Mono','Consolas','Microsoft YaHei UI';font-size:13px;background:#0a141f;color:#dfeaf6;border:1px solid #1d2e42;border-radius:8px;padding:10px;}
QProgressBar {border:1px solid #2a3c52;border-radius:5px;background:#0e1825;text-align:center;color:#d9e5f2;}
QProgressBar::chunk {background:#1d9b88;border-radius:4px;}
QTabWidget::pane {border:0;background:transparent;}
QTabBar::tab {color:#7f95ad;background:transparent;border:0;border-bottom:2px solid transparent;padding:8px 12px;margin-right:2px;font-weight:500;}
QTabBar::tab:selected {color:#e9f5ff;border-bottom:2px solid #5ce0c3;font-weight:600;}
QTabBar::tab:hover {color:#b9d7e9;}
QTabBar::tab:disabled {color:#4a5e75;}
QTabWidget#sideTabs QTabBar::tab {padding:10px 20px;font-size:14px;}
QListWidget::item {padding:5px;}
QListWidget::item:selected {background:#173d48;color:#e7fffb;}
QSplitter::handle {width:8px;background:transparent;}
QSplitter::handle:hover {background:#203348;}
QCheckBox {spacing:10px;color:#d5e2ef;}
QScrollBar:vertical {width:10px;background:#0b1521;border:0;}
QScrollBar:horizontal {height:10px;background:#0b1521;border:0;}
QScrollBar::handle {background:#30465e;border-radius:4px;min-width:16px;min-height:16px;}
QScrollBar::handle:hover {background:#3f5a77;}
QScrollBar::add-line,QScrollBar::sub-line {width:0;height:0;}
QToolTip {color:#e6eef8;background:#1b2a3c;border:1px solid #344d68;padding:5px;}
"""
