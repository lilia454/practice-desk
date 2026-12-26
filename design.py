import re
from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor, QFont, QIcon, QPainter, QPainterPath, QPalette, QPen, QPixmap,
    QSyntaxHighlighter, QTextCharFormat,
)
from PySide6.QtWidgets import QCheckBox, QPlainTextEdit, QWidget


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
        "Window":"#eff3f8", "WindowText":"#344866", "Base":"#ffffff", "AlternateBase":"#edf2f8",
        "Text":"#354967", "Button":"#f7f9fc", "ButtonText":"#334865",
        "Highlight":"#245cb0", "HighlightedText":"#ffffff", "PlaceholderText":"#687a90",
        "ToolTipBase":"#24354c", "ToolTipText":"#ffffff",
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
        for key, color in {"comment":"#9cacbd","string":"#b9de9a","keyword":"#c7abff","number":"#ffc18d","directive":"#84d4ed","call":"#8ec8ff"}.items():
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
        painter.setBrush(QColor("#19736e" if self.isChecked() else "#7a8da4"))
        painter.drawRoundedRect(QRectF(2, center-9, 36, 18), 9, 9)
        painter.setBrush(QColor("#ffffff"))
        painter.drawEllipse(QRectF(22 if self.isChecked() else 5, center-6.5, 13, 13))
        painter.setPen(QColor("#344866"))
        painter.drawText(self.rect().adjusted(49,0,0,0), Qt.AlignmentFlag.AlignVCenter, self.text())
        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#3067a3"), 1, Qt.PenStyle.DotLine))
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
        p.fillRect(event.rect(), QColor("#192538"))
        p.setFont(editor.font())
        block = editor.firstVisibleBlock()
        while block.isValid():
            top = round(editor.blockBoundingGeometry(block).translated(editor.contentOffset()).top())
            if top > event.rect().bottom():
                break
            height = round(editor.blockBoundingRect(block).height())
            if block.isVisible() and top + height >= event.rect().top():
                p.setPen(QColor("#c1d2e8" if block == editor.textCursor().block() else "#8094ad"))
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
        self.blockCountChanged.connect(self.update_gutter)
        self.updateRequest.connect(self.update_gutter)
        self.cursorPositionChanged.connect(self.gutter.update)
        self.update_gutter()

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
QWidget {font-family:'Microsoft YaHei UI';font-size:14px;color:#344866;}
QMainWindow,QWidget#base,QDialog,QMessageBox {background:#eff3f8;}
QFrame#rail {background:#19283b;border:0;}
QLabel#brand {color:#f3f8ff;font-size:23px;font-weight:700;}
QLabel#brandMark {background:#9ee4c8;border-radius:9px;}
QLabel#railTitle {font-size:12px;color:#a8bcd2;font-weight:600;}
QListWidget#navigation {background:transparent;border:0;outline:0;padding:0;color:#d4dfeb;}
QListWidget#navigation::item {border-radius:7px;padding:10px 6px;margin:2px 0;}
QListWidget#navigation::item:hover {background:#263950;}
QListWidget#navigation::item:selected {color:#ddfff1;background:#304b50;border-left:3px solid #97e3c2;}
QPushButton#railAction {text-align:left;color:#cbd9e8;background:transparent;border:0;padding:9px;}
QPushButton#railAction:hover {background:#2b4056;}
QFrame#card,QFrame#ioCard {background:#ffffff;border:1px solid #d5deea;border-radius:11px;}
QLabel#heading {font-size:24px;font-weight:700;color:#273d5b;}
QLabel#section,QLabel#ioTitle {font-weight:600;color:#354b68;}
QLabel#summary,QLabel#hint {color:#526782;}
QLabel#hint {font-size:12px;}
QLabel#formNote {color:#586c85;}
QPushButton,QToolButton,QComboBox {background:#ffffff;border:1px solid #cbd6e3;border-radius:6px;padding:6px 12px;color:#354c6a;}
QPushButton:hover,QToolButton:hover,QComboBox:hover {background:#edf4f9;border-color:#96afc7;}
QPushButton:focus,QToolButton:focus,QComboBox:focus,QLineEdit:focus,QPlainTextEdit:focus {border:1px solid #4986b6;}
QPushButton#submit {background:#166a68;border:1px solid #166a68;color:#ffffff;font-weight:600;padding:7px 17px;}
QPushButton#submit:hover {background:#105653;}
QPushButton#coach {background:#eeecf9;color:#625285;border-color:#d8d1eb;}
QPushButton:disabled,QPushButton#submit:disabled {background:#e8edf2;color:#697b90;border-color:#d3dbe5;}
QComboBox {padding-right:22px;}
QComboBox::drop-down {width:20px;border:0;background:transparent;}
QComboBox QAbstractItemView,QMenu {background:#fff;color:#354967;border:1px solid #cad6e4;padding:5px;selection-background-color:#ddedf4;selection-color:#214963;}
QMenu::item {padding:7px 18px;border-radius:4px;}
QMenu::item:selected {background:#ddedf4;color:#214963;}
QLineEdit,QPlainTextEdit,QListWidget,QScrollArea {background:#ffffff;color:#354967;border:1px solid #cfdae6;border-radius:6px;padding:6px;selection-background-color:#3067a3;selection-color:white;}
QPlainTextEdit#codeEditor {font-family:'Cascadia Mono','Consolas';font-size:15px;background:#1d2b40;color:#e3eaf5;border:1px solid #243750;border-radius:6px;padding:0;}
QPlainTextEdit#console {font-family:'Cascadia Mono','Microsoft YaHei UI';background:#fff;border:0;padding:0;color:#354b64;}
QTabWidget::pane {border:0;background:transparent;}
QTabBar::tab {color:#566a85;border:0;border-bottom:2px solid transparent;padding:8px 11px;margin-right:2px;}
QTabBar::tab:selected {color:#135f62;border-bottom:2px solid #197875;font-weight:600;}
QTabBar::tab:hover {color:#236c75;}
QTabBar::tab:disabled {color:#8692a4;}
QListWidget::item {padding:5px;}
QListWidget::item:selected {background:#ddedf2;color:#234b63;}
QSplitter::handle {width:8px;background:transparent;}
QCheckBox {spacing:10px;color:#344866;}
QScrollBar:vertical {width:10px;background:#e6ecf2;border:0;}
QScrollBar:horizontal {height:10px;background:#e6ecf2;border:0;}
QScrollBar::handle {background:#a6b5c7;border-radius:4px;min-width:16px;min-height:16px;}
QScrollBar::add-line,QScrollBar::sub-line {width:0;height:0;}
QToolTip {color:#f4f8ff;background:#263a54;border:0;padding:5px;}
"""
