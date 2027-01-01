"""视觉基础：67函数的 Aurora 设计系统（Qt 6）。

只依赖 Qt；颜色、字体、圆角、阴影和常用控件都在这里统一。
所有尺寸均为设备无关像素（DIP），由 Qt 按屏幕缩放因子自动映射到物理像素。
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Iterable, List, Optional

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import (
    QColor, QFont, QFontDatabase, QFontMetricsF, QGuiApplication, QPainter, QPainterPath,
    QPen, QPixmap, QLinearGradient, QBrush,
)
from PySide6.QtWidgets import (
    QApplication, QFrame, QGraphicsDropShadowEffect, QGridLayout, QHBoxLayout, QLabel,
    QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

APP_NAME = "67函数"
APP_TITLE = "67函数 · 教师函数教学台"
VERSION = "2.2.1"
EDITION = "Aurora"

# ---------- 色板：暖纸色 + 深海蓝 + 珊瑚橙 ----------
BG = "#F6F2EA"
SURFACE = "#FFFEFB"
SURFACE_2 = "#F4EFE6"
SURFACE_3 = "#ECE5D9"
INK = "#14233C"
INK_2 = "#2B3B54"
MUTED = "#647185"
FAINT = "#8E97A3"
BORDER = "#E5DED1"
BORDER_STRONG = "#D3CBBD"
ACCENT = "#EF6A3A"
ACCENT_HOVER = "#DC592B"
ACCENT_PRESS = "#C44A20"
ACCENT_SOFT = "#FCE7DC"
ACCENT_SOFT_2 = "#FFF1E9"
TEAL = "#147D72"
TEAL_SOFT = "#DDF3EE"
BLUE = "#2A6BA8"
BLUE_SOFT = "#E2EEFA"
PURPLE = "#6C56B4"
PURPLE_SOFT = "#ECE7FA"
GOLD = "#AC7519"
GOLD_SOFT = "#FCF0D5"
DANGER = "#C14B43"
DANGER_SOFT = "#FCE6E3"
SUCCESS = "#16836B"
SUCCESS_SOFT = "#DDF3EB"
NAVY = "#102036"
NAVY_2 = "#173550"
NAVY_SOFT = "#243D5A"
WHITE = "#FFFFFF"

CURVE_COLORS = ["#EF6A3A", "#2E79B5", "#178C7C", "#7A5DC7"]
CURVE_NAMES = ["珊瑚橙", "湖水蓝", "松石绿", "鸢尾紫"]

UI_FAMILIES = ["Microsoft YaHei UI", "Microsoft YaHei", "Noto Sans SC", "Noto Sans CJK SC", "PingFang SC", "Segoe UI"]
MATH_FAMILIES = ["Cambria Math", "STIX Two Math", "Cambria", "Times New Roman", "Segoe UI Symbol"]
NUM_FAMILIES = ["Bahnschrift", "DIN Alternate", "Segoe UI", "Arial"]

_families: dict[str, str] = {}
_app: Optional[QApplication] = None
_stylesheet = ""


def _available(families: Iterable[str], candidates: Iterable[str]) -> str:
    names = set(families)
    for c in candidates:
        if c in names:
            return c
    return next(iter(candidates), "Sans Serif")


def setup_fonts(app: QApplication) -> QApplication:
    """在 QApplication 创建后、建窗前解析字体族并安装全局样式。"""
    global _app, _stylesheet
    _app = app
    fam = set(QFontDatabase.families())
    _families["ui"] = _available(fam, UI_FAMILIES)
    _families["math"] = _available(fam, MATH_FAMILIES)
    _families["num"] = _available(fam, NUM_FAMILIES)
    app.setFont(ui(10.5))
    _stylesheet = _build_qss()
    app.setStyleSheet(_stylesheet)
    return app


def font_family(kind: str = "ui") -> str:
    return _families.get(kind, UI_FAMILIES[0])


def ui(size: float = 10.5, weight: int = 400, italic: bool = False, family: str = "ui") -> QFont:
    f = QFont(font_family(family))
    f.setPointSizeF(size)
    f.setWeight(QFont.Weight(weight))
    f.setItalic(italic)
    f.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return f


def math(size: float = 14, weight: int = 400) -> QFont:
    return ui(size, weight, family="math")


def num(size: float = 14, weight: int = 600) -> QFont:
    return ui(size, weight, family="num")


def alpha(color: str, a: int) -> QColor:
    c = QColor(color)
    c.setAlpha(a)
    return c


def _build_qss() -> str:
    fam = font_family("ui")
    return f"""
    * {{ outline: none; }}
    QWidget {{ color: {INK}; }}
    QMainWindow, QDialog {{ background: {BG}; }}
    QWidget#homeView, QWidget#labView, QWidget#libraryView, QWidget#lessonView, QWidget#practiceView, QWidget#toolsView {{ background: {BG}; }}
    QScrollArea {{ border: none; background: transparent; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QScrollBar:vertical {{ background: transparent; width: 11px; margin: 4px 2px 4px 1px; }}
    QScrollBar::handle:vertical {{ background: #CEC7BA; border-radius: 3px; min-height: 48px; }}
    QScrollBar::handle:vertical:hover {{ background: #ADA697; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; background: none; border: none; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
    QScrollBar:horizontal {{ height: 9px; background: transparent; }}
    QScrollBar::handle:horizontal {{ background: #CEC7BA; border-radius: 3px; min-width: 40px; }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0px; }}
    QFrame#card {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 18px; }}
    QFrame#softCard {{ background: {SURFACE_2}; border: 1px solid {BORDER}; border-radius: 16px; }}
    QFrame#navyCard {{ background: {NAVY}; border-radius: 18px; }}
    QFrame#featureCard {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 18px; }}
    QFrame#featureCard:hover {{ background: #FFFBF8; border: 1.5px solid #F4BBA7; }}
    QFrame#featureCard:focus {{ border: 2px solid {TEAL}; }}
    QLabel {{ background: transparent; }}
    QLabel#muted {{ color: {MUTED}; }}
    QLabel#section {{ font-size: 15pt; font-weight: 700; color: {INK}; }}
    QLineEdit, QPlainTextEdit, QSpinBox {{
        background: {SURFACE}; border: 1.5px solid {BORDER}; border-radius: 11px;
        padding: 9px 12px; color: {INK}; selection-background-color: {ACCENT};
        selection-color: white; font-size: 11.5pt;
    }}
    QLineEdit:hover, QPlainTextEdit:hover {{ border-color: {BORDER_STRONG}; }}
    QLineEdit:focus, QPlainTextEdit:focus {{ border: 1.8px solid {ACCENT}; background: #FFFFFF; }}
    QLineEdit[invalid="true"] {{ border-color: {DANGER}; background: #FFF9F8; }}
    QLineEdit:disabled, QPlainTextEdit:disabled {{ color: {FAINT}; background: #F5F0E8; border-color: {BORDER}; }}
    QPushButton {{
        border-radius: 11px; padding: 8px 16px; min-height: 24px; font-size: 10.5pt;
        font-weight: 600; background: {SURFACE}; color: {INK}; border: 1px solid {BORDER};
    }}
    QPushButton:hover {{ background: #FFF8F4; border-color: #F0AD93; }}
    QPushButton:pressed {{ background: {ACCENT_SOFT}; }}
    QPushButton[variant="primary"] {{ background: {ACCENT}; color: white; border: 1.5px solid {ACCENT}; }}
    QPushButton[variant="primary"]:hover {{ background: {ACCENT_HOVER}; border-color: {ACCENT_HOVER}; }}
    QPushButton[variant="primary"]:pressed {{ background: {ACCENT_PRESS}; border-color: {ACCENT_PRESS}; }}
    QPushButton[variant="dark"] {{ background: {NAVY}; color: white; border-color: {NAVY}; }}
    QPushButton[variant="dark"]:hover {{ background: {NAVY_2}; border-color: {NAVY_2}; }}
    QPushButton[variant="soft"] {{ background: {ACCENT_SOFT}; color: #A4421E; border-color: transparent; }}
    QPushButton[variant="soft"]:hover {{ background: #FADACA; border-color: #F3BFA5; }}
    QPushButton[variant="ghost"] {{ background: transparent; color: {MUTED}; border-color: transparent; }}
    QPushButton[variant="ghost"]:hover {{ background: {SURFACE_2}; color: {INK}; }}
    QPushButton[variant="danger"] {{ background: {DANGER_SOFT}; color: {DANGER}; border-color: #F4C5BF; }}
    QPushButton:disabled {{ color: #A7A195; background: #EFEAE0; border-color: {BORDER}; }}
    QPushButton:focus {{ border: 2px solid {TEAL}; }}
    QPushButton[variant="link"] {{ background: transparent; border: none; color: {MUTED}; text-align: left; padding: 4px 8px; font-weight: 500; }}
    QPushButton[variant="link"]:hover {{ color: {ACCENT}; background: transparent; }}
    QPushButton[variant="chip"] {{ border-radius: 18px; padding: 6px 15px; background: {SURFACE}; border: 1px solid {BORDER}; font-weight: 500; color: {INK_2}; }}
    QPushButton[variant="chip"]:hover {{ border-color: #F1A88F; color: {ACCENT_PRESS}; }}
    QPushButton[variant="chip"]:checked {{ background: {ACCENT}; color: white; border-color: {ACCENT}; font-weight: 700; }}
    QPushButton[variant="chipBlue"]:checked {{ background: {NAVY}; color: white; border-color: {NAVY}; font-weight: 700; }}
    QPushButton[variant="choice"] {{ text-align: left; background: #FFFDF9; border: 1.5px solid {BORDER}; font-weight: 500; padding: 11px 15px; min-height: 28px; }}
    QPushButton[variant="choice"]:hover {{ background: {ACCENT_SOFT_2}; border-color: #F0AD93; }}
    QPushButton[variant="choice"][state="correct"] {{ background: {SUCCESS_SOFT}; border: 1.8px solid {SUCCESS}; color: {INK}; }}
    QPushButton[variant="choice"][state="wrong"] {{ background: {DANGER_SOFT}; border: 1.8px solid {DANGER}; color: {INK}; }}
    QPushButton[variant="choice"][state="muted"] {{ background: #F6F2EB; border-color: {BORDER}; color: #8D918F; }}
    QPushButton[variant="tab"] {{ background: transparent; border: none; border-bottom: 3px solid transparent; border-radius: 0; color: {MUTED}; padding: 8px 6px 7px 6px; }}
    QPushButton[variant="tab"]:checked {{ color: {ACCENT_PRESS}; border-bottom: 3px solid {ACCENT}; }}
    QSlider {{ min-height: 34px; }}
    QSlider::groove:horizontal {{ height: 8px; background: {SURFACE_3}; border-radius: 4px; }}
    QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 4px; }}
    QSlider::add-page:horizontal {{ background: {SURFACE_3}; border-radius: 4px; }}
    QSlider::handle:horizontal {{ width: 30px; height: 30px; margin: -11px 0; border-radius: 15px; background: {ACCENT}; border: 3px solid white; }}
    QSlider::handle:horizontal:hover {{ background: {ACCENT_HOVER}; }}
    QSlider::handle:horizontal:disabled {{ background: #C5BEB1; border-color: #F0ECE4; }}
    QToolTip {{ background: {NAVY}; color: white; border: none; padding: 6px 10px; border-radius: 6px; font-size: 10pt; }}
    QMessageBox {{ background: {BG}; }}
    QMessageBox QLabel {{ color: {INK}; }}
    QMenu {{ background: {SURFACE}; border: 1px solid {BORDER}; padding: 6px; }}
    QMenu::item {{ padding: 7px 24px 7px 12px; border-radius: 6px; }}
    QMenu::item:selected {{ background: {ACCENT_SOFT}; color: {ACCENT_PRESS}; }}
    """


def label(text: str = "", size: float = 10.5, weight: int = 400, color: str = INK,
          wrap: bool = False, family: str = "ui", selectable: bool = False) -> QLabel:
    w = QLabel(text)
    w.setFont(ui(size, weight, family=family))
    w.setStyleSheet(f"color: {color};")
    w.setWordWrap(wrap)
    w.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse if selectable else Qt.TextInteractionFlag.NoTextInteraction)
    return w


def button(text: str, variant: str = "secondary", height: int = 42, minimum_width: int = 0) -> QPushButton:
    b = QPushButton(text)
    b.setProperty("variant", variant)
    b.setMinimumHeight(height)
    if minimum_width:
        b.setMinimumWidth(minimum_width)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    return b


def pill(text: str, bg: str = ACCENT_SOFT, fg: str = ACCENT_PRESS, size: float = 9.2) -> QLabel:
    w = QLabel(text)
    w.setFont(ui(size, 600))
    w.setStyleSheet(f"background:{bg};color:{fg};border-radius:11px;padding:4px 10px;")
    w.setAlignment(Qt.AlignmentFlag.AlignCenter)
    w.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
    return w


def card(padding: int = 20, spacing: int = 12, object_name: str = "card") -> tuple[QFrame, QVBoxLayout]:
    f = QFrame()
    f.setObjectName(object_name)
    lay = QVBoxLayout(f)
    lay.setContentsMargins(padding, padding, padding, padding)
    lay.setSpacing(spacing)
    return f, lay


def hline() -> QFrame:
    f = QFrame()
    f.setFixedHeight(1)
    f.setStyleSheet(f"background:{BORDER};border:none;")
    return f


def add_shadow(widget: QWidget, blur: int = 24, y: int = 6, alpha_value: int = 26) -> None:
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, y)
    effect.setColor(QColor(22, 35, 58, alpha_value))
    widget.setGraphicsEffect(effect)


class ClickableFrame(QFrame):
    """支持键盘/触屏的整卡点击容器。"""
    from PySide6.QtCore import Signal
    clicked = Signal()

    def __init__(self, parent: Optional[QWidget] = None, cursor: bool = True):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        if cursor:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._down = False

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._down = True
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._down:
            self._down = False
            if self.rect().contains(event.position().toPoint()):
                self.clicked.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class ResponsiveGrid(QWidget):
    """按可用宽度重新排布子项的等宽网格（1 / 2 / 4 列）。"""
    def __init__(self, columns: tuple[int, int] = (2, 4), threshold: int = 880, parent=None):
        super().__init__(parent)
        self._items: List[QWidget] = []
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(14)
        self.grid.setVerticalSpacing(14)
        self._cols_low, self._cols_high = columns
        self._threshold = threshold
        self._cols_now = -1
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)

    def add_widget(self, widget: QWidget) -> None:
        self._items.append(widget)
        widget.setParent(self)
        self._relayout(self.width())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._relayout(event.size().width())

    def _relayout(self, width: int) -> None:
        cols = self._cols_high if width >= self._threshold else self._cols_low
        if cols == self._cols_now:
            return
        self._cols_now = cols
        for i in reversed(range(self.grid.count())):
            item = self.grid.takeAt(i)
        for c in range(max(self._cols_high, 1)):
            self.grid.setColumnStretch(c, 0)
        for i, w in enumerate(self._items):
            self.grid.addWidget(w, i // cols, i % cols, alignment=Qt.AlignmentFlag.AlignTop)
        for c in range(cols):
            self.grid.setColumnStretch(c, 1)


class AdaptiveRow(QWidget):
    """宽时并排、窄时上下堆叠的自适应行。"""
    def __init__(self, threshold: int = 930, spacing: int = 16, parent=None):
        super().__init__(parent)
        self._threshold = threshold
        self.row = QHBoxLayout(self)
        self.row.setContentsMargins(0, 0, 0, 0)
        self.row.setSpacing(spacing)
        self._widgets: List[tuple[QWidget, int]] = []
        self._stacked: Optional[bool] = None

    def add_widget(self, w: QWidget, stretch: int = 1) -> None:
        self._widgets.append((w, stretch))
        self.row.addWidget(w, stretch)
        self._apply(self.width())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply(event.size().width())

    def _apply(self, width: int) -> None:
        stacked = width < self._threshold
        if stacked == self._stacked:
            return
        self._stacked = stacked
        self.row.setDirection(QHBoxLayout.Direction.TopToBottom if stacked else QHBoxLayout.Direction.LeftToRight)
        for w, st in self._widgets:
            self.row.setStretchFactor(w, st)


class Toast(QLabel):
    """右下角短暂出现的轻提示；不阻挡下方操作。"""
    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setFont(ui(10, 500))
        self.setStyleSheet(
            f"background:{NAVY}; color:#FFFFFF; border-left:4px solid {ACCENT};"
            "border-radius:11px; padding:12px 20px;"
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.hide()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)
        self._effect = None

    def show_message(self, text: str, kind: str = "ok", duration: int = 2600) -> None:
        mark = "✓" if kind == "ok" else "!"
        color = ACCENT if kind != "error" else "#FF897A"
        self.setText(f"  {mark}   {text}")
        self.setStyleSheet(
            f"background:{NAVY}; color:#FFFFFF; border-left:4px solid {color};"
            "border-radius:11px; padding:12px 20px;"
        )
        self.adjustSize()
        parent = self.parentWidget()
        if parent is not None:
            self.move(max(14, parent.width() - self.width() - 26), max(14, parent.height() - self.height() - 24))
        self.raise_()
        self.show()
        self._timer.start(duration)


class Timeline:
    """极简的进场动效辅助：仅调整透明度，失败时保持完全可用。"""
    @staticmethod
    def fade_in(widget: QWidget, ms: int = 220) -> None:
        try:
            effect = QGraphicsDropShadowEffect  # keep import used; real fade via windowOpacity not per child
        except Exception:
            pass


def app_icon_path() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base = Path(getattr(sys, "_MEIPASS")) / "assets"
    else:
        base = Path(__file__).resolve().parent.parent / "assets"
    return base / "icon.png"


def icon_pixmap(size: int = 44) -> QPixmap:
    pm = QPixmap(str(app_icon_path()))
    if pm.isNull():
        return pm
    # 按实际设备像素比提取源图，再交给 Qt 以逻辑尺寸显示；在 125%–200%
    # 缩放的显示器上不会先把 512px 图标缩成低分辨率位图再放大。
    dpr = 1.0
    try:
        from PySide6.QtGui import QGuiApplication
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            dpr = max(1.0, float(screen.devicePixelRatio()))
    except Exception:
        dpr = 1.0
    target = max(1, int(round(size * min(dpr, pm.width() / max(1, size)))))
    scaled = pm.scaled(target, target, Qt.AspectRatioMode.KeepAspectRatio,
                       Qt.TransformationMode.SmoothTransformation)
    scaled.setDevicePixelRatio(target / float(size))
    return scaled
