"""67函数 Aurora —— PySide6 桌面主窗口与入口。

技术特点：Qt 原生高 DPI 缩放、矢量自绘图像/图标、触控友好的大热区、
离线运行；只保留专注计时器工具，不包含随机点名或分组。
"""
from __future__ import annotations

import base64
import copy
import ctypes
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

from PySide6.QtCore import QByteArray, QEvent, QPointF, QRectF, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import (
    QAction, QColor, QDesktopServices, QFont, QFontMetricsF, QGuiApplication, QIcon,
    QKeySequence, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient,
)
from PySide6.QtWidgets import (
    QAbstractButton, QApplication, QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel,
    QMainWindow, QMenu, QMessageBox, QPushButton, QScrollArea, QSizeGrip, QSizePolicy,
    QStackedWidget, QTextBrowser, QVBoxLayout, QWidget,
)

from . import qt_theme as T
from .qt_theme import button, label, pill
from .qt_home import HomeView
from .qt_lab import LabView
from .qt_library import LibraryView
from .qt_lesson import LessonView
from .qt_practice import PracticeView
from .qt_plot import RENDER_BACKEND_ENV
from .qt_tools import ToolsView


APP_TITLE = T.APP_TITLE
WORKSPACE_KIND = "67函数-workspace"
WORKSPACE_VERSION = 1
MAX_WORKSPACE_BYTES = 2 * 1024 * 1024
VIEW_TITLES = {"home": "教学工作台", "lab": "函数实验室", "library": "示例图库",
               "lesson": "示例图库", "practice": "随堂练习", "tools": "课堂工具"}
NAV_KEYS = ("home", "lab", "library", "practice", "tools")


def safe_filename(name: str) -> str:
    out = "".join(ch for ch in str(name) if ch not in '\\/:*?"<>|\r\n\t').strip(" .")
    return out[:80] or "67函数"


def _assets_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "assets"
    return Path(__file__).resolve().parent.parent / "assets"


def make_app_icon() -> QIcon:
    icon = QIcon()
    ico = _assets_dir() / "icon.ico"
    png = _assets_dir() / "icon.png"
    if ico.exists():
        icon.addFile(str(ico))
    if png.exists():
        icon.addFile(str(png))
    return icon


def default_data_dir() -> Path:
    env = os.environ.get("SIXTYSEVEN_DATA_DIR")
    if env:
        return Path(env)
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    if base:
        return Path(base) / "67函数"
    return Path.home() / ".67function"


# --------------------------------------------------------------------------- #
#  Aurora 侧栏：全部用 QPainter 绘制矢量图标，任意 DPI 都清晰
# --------------------------------------------------------------------------- #
class NavButton(QAbstractButton):
    def __init__(self, key: str, text: str, symbol: str, compact_text: str, parent=None):
        super().__init__(parent)
        self.key = key
        self.symbol = symbol
        self.compact_text = compact_text
        self.setText(text)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(f"打开{text}")
        self.setToolTip(text)
        self.compact = False
        self.setMinimumHeight(52)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_compact(self, value: bool):
        self.compact = value
        self.setFixedHeight(64 if value else 52)
        self.updateGeometry()
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(84 if self.compact else 196, 64 if self.compact else 52)

    def _draw_icon(self, p: QPainter, cx: float, cy: float, color: QColor):
        pen = QPen(color, 1.9)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        if self.key == "home":
            path = QPainterPath()
            path.moveTo(cx - 9, cy - 0.5)
            path.lineTo(cx, cy - 8.5)
            path.lineTo(cx + 9, cy - 0.5)
            p.drawPath(path)
            path = QPainterPath()
            path.moveTo(cx - 6.6, cy - 1.0)
            path.lineTo(cx - 6.6, cy + 8.0)
            path.lineTo(cx + 6.6, cy + 8.0)
            path.lineTo(cx + 6.6, cy - 1.0)
            p.drawPath(path)
            p.drawLine(QPointF(cx - 2.2, cy + 8), QPointF(cx - 2.2, cy + 2.6))
            p.drawLine(QPointF(cx - 2.2, cy + 2.6), QPointF(cx + 2.2, cy + 2.6))
            p.drawLine(QPointF(cx + 2.2, cy + 2.6), QPointF(cx + 2.2, cy + 8))
        elif self.key == "lab":
            f = T.math(18.5, 600)
            f.setItalic(True)
            p.setFont(f)
            p.setPen(color)
            p.drawText(QRectF(cx - 13, cy - 14, 26, 28), Qt.AlignmentFlag.AlignCenter, "ƒ")
        elif self.key == "library":
            for dy in (-6.2, 0.0, 6.2):
                p.setBrush(color)
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(QPointF(cx - 8.4, cy + dy), 1.4, 1.4)
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(pen)
                p.drawLine(QPointF(cx - 4.3, cy + dy), QPointF(cx + 8.8, cy + dy))
        elif self.key == "practice":
            p.save()
            p.translate(cx, cy)
            p.rotate(-45)
            path = QPainterPath()
            path.addRoundedRect(QRectF(-10, -4, 14, 8), 1.4, 1.4)
            p.drawPath(path)
            path = QPainterPath()
            path.moveTo(4, -4)
            path.lineTo(10.5, 0)
            path.lineTo(4, 4)
            path.closeSubpath()
            p.drawPath(path)
            p.drawLine(QPointF(4, -4), QPointF(4, 4))
            p.drawLine(QPointF(-6.8, -4), QPointF(-6.8, 4))
            p.restore()
        else:  # timer
            p.drawEllipse(QPointF(cx, cy + 1.2), 8.2, 8.2)
            p.drawLine(QPointF(cx, cy + 1.2), QPointF(cx, cy - 4.0))
            p.drawLine(QPointF(cx, cy + 1.2), QPointF(cx + 4.0, cy + 3.0))
            p.drawLine(QPointF(cx - 3.2, cy - 10.8), QPointF(cx + 3.2, cy - 10.8))
            p.drawLine(QPointF(cx, cy - 10.8), QPointF(cx, cy - 7.4))

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        r = QRectF(self.rect()).adjusted(0.8, 0.8, -0.8, -0.8)
        active = self.isChecked()
        hover = self.underMouse() or self.hasFocus()
        if active:
            g = QLinearGradient(r.topLeft(), r.bottomRight())
            g.setColorAt(0.0, QColor(239, 106, 58, 88))
            g.setColorAt(1.0, QColor(239, 106, 58, 34))
            p.setPen(QPen(QColor(255, 170, 130, 100), 1.1))
            p.setBrush(g)
            p.drawRoundedRect(r, 12, 12)
            # 左侧的橙色标线
            bar = QPainterPath()
            bar.addRoundedRect(QRectF(0, r.center().y() - 14, 4, 28), 2, 2)
            p.fillPath(bar, QColor("#FF8655"))
            icon_col = QColor("#FFB594")
            text_col = QColor("#FFFFFF")
        else:
            if hover:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(255, 255, 255, 20))
                p.drawRoundedRect(r, 12, 12)
            icon_col = QColor("#9EB5CC")
            text_col = QColor("#D4DFEA")
        if self.compact:
            self._draw_icon(p, r.center().x(), r.center().y() - 10.5, icon_col)
            p.setFont(T.ui(8.1, 600 if active else 500))
            p.setPen(text_col)
            p.drawText(QRectF(r.left(), r.center().y() + 4, r.width(), 23),
                       Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, self.compact_text)
        else:
            self._draw_icon(p, r.left() + 28, r.center().y(), icon_col)
            p.setFont(T.ui(10.6, 600 if active else 500))
            p.setPen(text_col)
            p.drawText(QRectF(r.left() + 51, r.top(), r.width() - 56, r.height()),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())
        if self.hasFocus() and not active:
            p.setPen(QPen(QColor("#8EC8D9"), 1.0, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 11, 11)
        p.end()

    def enterEvent(self, e):
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.update()
        super().leaveEvent(e)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.click()
            return
        super().keyPressEvent(e)


class SideBar(QWidget):
    """Aurora 的深海军蓝侧栏；支持普通与紧凑两种布局。"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sideBar")
        self.compact = False
        self.setMinimumWidth(84)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 22, 16, 16)
        lay.setSpacing(0)
        self.top_row = QHBoxLayout()
        self.top_row.setSpacing(10)
        self.logo = QLabel()
        self.logo.setPixmap(T.icon_pixmap(50))
        self.logo.setFixedSize(50, 50)
        self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo.setStyleSheet("background:transparent; border:none;")
        self.top_row.addWidget(self.logo)
        self.brand_box = QWidget()
        self.brand_box.setStyleSheet("background:transparent;")
        bl = QVBoxLayout(self.brand_box)
        bl.setContentsMargins(0, 1, 0, 0)
        bl.setSpacing(0)
        brand = QLabel("67函数")
        brand.setFont(T.ui(19.5, 700))
        brand.setStyleSheet("color:#FFFFFF; background:transparent;")
        sub = QLabel("教师函数教学台")
        sub.setFont(T.ui(8.0, 400))
        sub.setStyleSheet("color:#9FB4C8; background:transparent;")
        bl.addWidget(brand)
        bl.addWidget(sub)
        self.top_row.addWidget(self.brand_box)
        self.top_row.addStretch(1)
        lay.addLayout(self.top_row)
        lay.addSpacing(27)
        self.caption = QLabel("教学工作台")
        self.caption.setFont(T.ui(8.0, 500))
        self.caption.setStyleSheet("color:#8099B1; background:transparent; padding-left:12px;")
        lay.addWidget(self.caption)
        lay.addSpacing(6)
        self.nav_buttons: Dict[str, NavButton] = {}
        for key, text, symbol, short in (
            ("home", "教学工作台", "⌂", "工作台"), ("lab", "函数实验室", "ƒ", "实验室"),
            ("library", "示例图库", "▤", "示例库"), ("practice", "随堂练习", "✎", "练习"),
            ("tools", "课堂工具", "◷", "计时器"),
        ):
            b = NavButton(key, text, symbol, short)
            self.nav_buttons[key] = b
            lay.addWidget(b)
            lay.addSpacing(7)
        lay.addStretch(1)
        self.tip = QFrame()
        self.tip.setObjectName("sideTip")
        self.tip.setStyleSheet(f"QFrame#sideTip {{ background:rgba(255,255,255,16); border:1px solid rgba(144,180,210,42); border-radius:12px; }}")
        tl = QVBoxLayout(self.tip)
        tl.setContentsMargins(13, 12, 12, 13)
        tl.setSpacing(5)
        tt = QLabel("课堂小提示")
        tt.setFont(T.ui(8.6, 700))
        tt.setStyleSheet("color:#FFB18E; background:transparent;")
        tip_body = QLabel("先让学生观察图像、提出猜想，再用滑块验证。")
        tip_body.setFont(T.ui(8.9, 400))
        tip_body.setWordWrap(True)
        tip_body.setStyleSheet("color:#D9E5F0; background:transparent;")
        tl.addWidget(tt)
        tl.addWidget(tip_body)
        self.tip.setFixedWidth(176)
        lay.addWidget(self.tip, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(16)
        self.link_guide = self._side_link("使用指南与快捷键")
        self.link_about = self._side_link("关于 67函数")
        lay.addWidget(self.link_guide, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addWidget(self.link_about, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(7)
        self.footer = QLabel(f"v{T.VERSION}  ·  Aurora")
        self.footer.setFont(T.ui(8.1, 400))
        self.footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.footer.setStyleSheet("color:#7890A8; background:transparent;")
        lay.addWidget(self.footer)

    def _side_link(self, text: str) -> QPushButton:
        b = QPushButton(text)
        b.setFlat(True)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setFont(T.ui(8.9, 500))
        b.setMinimumHeight(28)
        b.setStyleSheet("QPushButton { color:#BDD0E2; background:transparent; border:none; padding:4px 8px; font-weight:500; }"
                        "QPushButton:hover { color:#FFFFFF; background:rgba(255,255,255,18); border:none; }"
                        "QPushButton:focus { color:#FFFFFF; border:1px solid #6BA6C4; }")
        return b

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        g = QLinearGradient(0, 0, self.width(), self.height())
        g.setColorAt(0.0, QColor("#0B1A2D"))
        g.setColorAt(0.55, QColor("#102740"))
        g.setColorAt(1.0, QColor("#153854"))
        p.fillRect(self.rect(), g)
        # 右上角的柔光
        glow = QRadialGradient(QPointF(self.width() * 0.92, 36), 230)
        glow.setColorAt(0.0, QColor(40, 142, 183, 56))
        glow.setColorAt(1.0, QColor(40, 142, 183, 0))
        p.fillRect(self.rect(), glow)
        p.setPen(QPen(QColor(255, 255, 255, 15), 1))
        p.drawLine(self.width() - 1, 0, self.width() - 1, self.height())
        p.end()

    def set_compact(self, value: bool):
        if value == self.compact:
            return
        self.compact = value
        self.setFixedWidth(84 if value else 228)
        self.layout().setContentsMargins(10 if value else 16, 18 if value else 22, 10 if value else 16, 14 if value else 16)
        self.logo.setPixmap(T.icon_pixmap(42 if value else 50))
        self.logo.setFixedSize(42 if value else 50, 42 if value else 50)
        self.brand_box.setVisible(not value)
        self.caption.setVisible(not value)
        self.tip.setVisible(not value)
        self.footer.setVisible(not value)
        if value:
            self.top_row.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            self.link_guide.setText("指南")
            self.link_about.setText("关于")
        else:
            self.top_row.setAlignment(Qt.AlignmentFlag.AlignLeft)
            self.link_guide.setText("使用指南与快捷键")
            self.link_about.setText("关于 67函数")
        for b in self.nav_buttons.values():
            b.set_compact(value)
        self.update()


class GuideDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("使用指南 · 67函数")
        self.setModal(False)
        self.resize(880, 750)
        self.setMinimumSize(600, 480)
        self.setStyleSheet(f"QDialog {{ background:{T.BG}; }}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(12)
        top = QHBoxLayout()
        heading = QLabel("67函数 · 使用指南")
        heading.setFont(T.ui(21.5, 700))
        heading.setStyleSheet(f"color:{T.INK};")
        top.addWidget(heading)
        top.addStretch(1)
        top.addWidget(pill("Aurora  ·  v" + T.VERSION, T.ACCENT_SOFT, T.ACCENT_PRESS, 8.8), alignment=Qt.AlignmentFlag.AlignVCenter)
        lay.addLayout(top)
        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(False)
        self.browser.setFrameShape(QFrame.Shape.NoFrame)
        self.browser.setStyleSheet(
            f"QTextBrowser {{ background:{T.SURFACE}; border:1px solid {T.BORDER}; border-radius:16px; "
            "padding:16px 22px; color:#263449; font-size:10.6pt; }"
        )
        self.browser.setHtml(GUIDE_HTML)
        lay.addWidget(self.browser, 1)
        bottom = QHBoxLayout()
        hint = QLabel("提示：按 F1 可随时打开本指南；按 Esc 关闭此窗口。")
        hint.setFont(T.ui(9.0, 400))
        hint.setStyleSheet(f"color:{T.MUTED};")
        bottom.addWidget(hint)
        bottom.addStretch(1)
        close = button("我知道了", "primary", 40, 104)
        close.clicked.connect(self.close)
        bottom.addWidget(close)
        lay.addLayout(bottom)


class AboutDialog(QDialog):
    def __init__(self, parent=None, on_guide=None):
        super().__init__(parent)
        self.setWindowTitle("关于 67函数")
        self.setModal(True)
        self.setFixedWidth(570)
        self.setStyleSheet(f"QDialog {{ background:{T.BG}; }}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(26, 22, 26, 18)
        lay.setSpacing(12)
        self.hero = QFrame()
        self.hero.setStyleSheet(f"QFrame {{ background:{T.NAVY}; border-radius:17px; }}")
        hl = QHBoxLayout(self.hero)
        hl.setContentsMargins(20, 16, 20, 16)
        hl.setSpacing(14)
        logo = QLabel()
        logo.setFixedSize(62, 62)
        logo.setPixmap(T.icon_pixmap(62))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet("background:transparent;")
        hl.addWidget(logo)
        tv = QVBoxLayout()
        tv.setSpacing(1)
        name = QLabel("67函数")
        name.setFont(T.ui(24.0, 700))
        name.setStyleSheet("color:white;background:transparent;")
        tag = QLabel(f"教师函数教学台  ·  {T.VERSION}  Aurora")
        tag.setFont(T.ui(9.5, 400))
        tag.setStyleSheet("color:#E6F0FA;background:transparent;")
        tv.addWidget(name)
        tv.addWidget(tag)
        hl.addLayout(tv)
        hl.addStretch(1)
        lay.addWidget(self.hero)
        title = QLabel("让每一个函数，都被看见。")
        title.setFont(T.ui(19.5, 700))
        title.setStyleSheet(f"color:{T.INK};")
        lay.addWidget(title)
        desc = QLabel("为数学教师准备的桌面函数教学工作台，把表达式、图像与课堂互动放进同一个地方。")
        desc.setWordWrap(True)
        desc.setFont(T.ui(9.9, 400))
        desc.setStyleSheet(f"color:{T.INK_2};")
        lay.addWidget(desc)
        features = [
            ("ƒ", T.ACCENT, T.ACCENT_SOFT, "函数实验室：多函数绘图、参数滑块、数值分析与高清导出"),
            ("▤", T.BLUE, "#E5EFF9", "示例图库：12 个精选教学场景，配套教案与探究问题"),
            ("✎", T.SUCCESS, T.TEAL_SOFT, "随堂练习：即时反馈、教学解析与可打印试卷"),
            ("◷", "#8859B4", "#F1EAF9", "课堂工具：专注计时器，可暂停、继续与重置"),
        ]
        for symbol, color, soft, text in features:
            row = QHBoxLayout()
            row.setSpacing(10)
            badge = QLabel(symbol)
            badge.setFixedSize(27, 27)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setFont(T.ui(11.5, 700))
            badge.setStyleSheet(f"background:{soft}; color:{color}; border-radius:8px;")
            row.addWidget(badge)
            t = QLabel(text)
            t.setFont(T.ui(9.6, 400))
            t.setStyleSheet(f"color:{T.INK_2};")
            row.addWidget(t, 1)
            lay.addLayout(row)
        tech = QLabel("PySide6 / Qt  ·  实时看图可选 OpenGL GPU 加速 / CPU 兼容渲染  ·  离线运行，不收集数据  ·  适配高 DPI 与触控")
        tech.setWordWrap(True)
        tech.setFont(T.ui(8.9, 400))
        tech.setStyleSheet(f"color:{T.MUTED}; background:{T.SURFACE_2}; border-radius:10px; padding:10px 12px;")
        lay.addWidget(tech)
        bottom = QHBoxLayout()
        gb = button("查看使用指南", "secondary", 40, 122)
        if on_guide:
            gb.clicked.connect(lambda: (self.accept(), on_guide()))
        bottom.addWidget(gb)
        bottom.addStretch(1)
        close = button("关闭", "dark", 40, 88)
        close.clicked.connect(self.accept)
        bottom.addWidget(close)
        lay.addLayout(bottom)


GUIDE_HTML = """
<style>
 h2 { color:#14233C; font-size:15pt; margin-top:18px; margin-bottom:8px; }
 p { color:#2A3B50; font-size:10.6pt; margin-top:5px; margin-bottom:7px; }
 li { color:#2A3B50; font-size:10.6pt; margin-top:4px; margin-bottom:5px; }
 .tip { background-color:#FCE7DC; color:#8E3D1D; padding:9px; }
 .code { font-family:'Cambria Math','Consolas',monospace; background-color:#F4EFE6; color:#14233C; }
 .muted { color:#647185; font-size:9.6pt; }
</style>
<p class="muted">一个为数学教师准备的离线函数教学工作台。界面自适应不同分辨率与显示缩放，支持鼠标、键盘以及触屏操作。</p>
<h2>一、五个入口，覆盖一节课的始终</h2>
<ul>
<li><b>教学工作台</b>：从这里进入各模块，或一键打开常用函数场景。</li>
<li><b>函数实验室</b>：输入表达式、拖动参数滑块、触控平移缩放，实时观察图像与数值特征。</li>
<li><b>示例图库</b>：12 个精选教学场景；可搜索、筛选分类，在实验室打开或查看配套教师教案。</li>
<li><b>随堂练习</b>：选择知识板块和题量，随机组卷、即时反馈；可导出适合 A4 打印的网页试卷。</li>
<li><b>课堂工具</b>：专注计时器，预设 1 / 3 / 5 / 10 分钟，可加减时长、暂停、继续与重置。</li>
</ul>
<h2>二、函数实验室 · 输入与手势</h2>
<p>四个函数槽位 <span class="code">f₁(x) ～ f₄(x)</span>，最多同时绘制四条曲线。直接修改表达式后会自动更新；点击左侧彩色圆点把该函数设为“当前函数”，零点和极值标记、右侧图像观察都会跟随当前函数。</p>
<p><b>支持的数学表达式：</b><span class="code">a*(x-c)^2+d　a*sin(b*x+c)+d　a/x　a*abs(x-c)+d　a*x^3-x　exp(x)　ln(x)　sqrt(x)</span></p>
<p>可使用 <span class="code">+ − × ÷ ^</span>、括号与常见隐式乘法；常量 <span class="code">π</span> 写作 <span class="code">pi</span>。函数包括 sin、cos、tan、asin、acos、atan、sinh、cosh、tanh、exp、ln、lg、abs、sqrt、floor、ceil、sign、round 等。</p>
<p><b>触屏手势：</b>单指按住图像拖动即可平移；双指捏合可缩放；双击复位。右侧的滑块圆柄与按钮热区均已放大，也可直接用键盘操作。</p>
<p><b>鼠标键盘：</b>在图像上滚动滚轮，以指针位置为中心缩放；按住左键拖动平移；双击图像或按 <b>Home / 0</b> 复位。<b>＋ / −</b> 以图像中心缩放。可用 Tab 键在控件间移动，空格或回车激活按钮。</p>
<p><b>单独看图：</b>点击实验室右上角的「单独看图」，会隐藏侧栏、菜单和编辑面板，把当前函数的图像放大到整个窗口；缩放、平移和悬浮读数照常可用。点击「退出看图」或按 <b>Esc</b> 返回，同一窗口内当前的函数、参数与视窗都会保留。</p>
<p><b>GPU 加速看图：</b>实时函数图像默认尝试交给显卡的 OpenGL 管线绘制，画图卡片标题旁会显示「GPU 加速」；如果驱动或硬件不支持，会自动回退为「CPU 渲染」，不影响操作。可在菜单「工作台 → GPU 加速看图」随时切换。PNG / SVG 导出始终使用独立的 CPU 矢量渲染，以获得干净、可复现的高清结果。</p>
<h2>三、随堂练习与打印</h2>
<p>选择「二次函数 / 三角函数 / 指数与对数 / 函数概念」及 5、8、10 题，点击「换一组题」会用新随机种子重新组卷。点击一个选项即可提交；答错时高亮正确答案并显示解析，答题卡同步统计已作答、答对与正确率。</p>
<p>「显示答案解析」会在当前题显示教师参考答案，并让导出文件包含答案与解析；关闭时为仅含题目的学生版。点击「导出可打印试卷」选择保存位置，再用浏览器打开导出的 HTML 文件打印即可；建议 A4 纵向、默认边距、开启背景图形。</p>
<h2>四、课堂工具 · 专注计时器</h2>
<p>选择预设或按「− 1 分钟 / ＋ 1 分钟」调整时长，点击「开始计时」。计时中可以暂停与继续，重置回到所选时长；到点会响铃提示，并可「再来一轮」。计时离开本页后仍在后台继续。</p>
<h2>五、工作区、文件与快捷键</h2>
<ul>
<li><b>Ctrl+N</b> 新建实验；<b>Ctrl+O</b> 打开工作区；<b>Ctrl+S</b> 保存工作区。</li>
<li><b>Ctrl+1 ～ Ctrl+5</b> 切换工作台、实验室、示例图库、随堂练习、课堂工具。</li>
<li><b>Ctrl+E</b> 在实验室导出函数图像（PNG 高清图或 SVG 矢量图）。图像直接从矢量绘制设备输出，适合投影、打印和二次编辑。</li>
<li><b>F1</b> 使用指南；<b>Esc</b> 关闭对话框，或在实验室单独看图时退出看图。工作区是 JSON 文件，保存函数表达式、参数、视野与当前函数，下次可继续。</li>
</ul>
<p class="tip">数据与偏好仅保存在本机；软件离线运行，不收集任何信息。函数零点、极值、奇偶性来自当前观察窗口内的数值采样，是近似结论，请结合解析推理核对。</p>
"""


class FunctionTeacherApp(QMainWindow):
    """67函数 Aurora 的主窗口。"""
    def __init__(self, data_dir=None):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(make_app_icon())
        self.data_dir = Path(data_dir) if data_dir is not None else default_data_dir()
        self.settings_path = self.data_dir / "settings.json"
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        self.settings: Dict = self._read_settings()
        self.dialog_dir = str(self.settings.get("dialog_dir") or (Path.home() / "Documents"))
        self.current_view = "home"
        self._compact_side: Optional[bool] = None
        self._guide_dialog: Optional[GuideDialog] = None
        self._about_dialog: Optional[AboutDialog] = None
        self.views: Dict[str, QWidget] = {}
        self._on_show_hooks = []
        self._suppress_backend_notice = False
        self._last_render_backend = "raster"
        self._build_ui()
        self._build_menus()
        self._restore_window()

    # ----------------------------- 设置与启动 ----------------------------- #
    def _read_settings(self) -> Dict:
        try:
            if self.settings_path.exists() and self.settings_path.stat().st_size < 512 * 1024:
                data = json.loads(self.settings_path.read_text(encoding="utf-8"))
                return data if isinstance(data, dict) else {}
        except Exception:
            pass
        return {}

    def get_setting(self, key: str, default=None):
        return copy.deepcopy(self.settings.get(key, default))

    def set_setting(self, key: str, value) -> bool:
        self.settings[key] = copy.deepcopy(value)
        return self._save_settings()

    def _save_settings(self) -> bool:
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            tmp = self.data_dir / "settings.tmp"
            tmp.write_text(json.dumps(self.settings, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, self.settings_path)
            return True
        except Exception:
            return False

    def _restore_window(self):
        screen = QGuiApplication.primaryScreen()
        avail = screen.availableGeometry() if screen is not None else None
        if avail is not None:
            w = min(1500, max(920, avail.width() - 72))
            h = min(960, max(590, avail.height() - 78))
            self.setMinimumSize(min(900, avail.width()), min(590, avail.height()))
            self.resize(w, h)
            self.move(avail.x() + (avail.width() - w) // 2, avail.y() + max(0, (avail.height() - h) // 2 - 8))
        else:
            self.resize(1440, 900)
        raw = self.settings.get("geometry")
        if isinstance(raw, str):
            try:
                self.restoreGeometry(QByteArray.fromBase64(raw.encode("ascii")))
            except Exception:
                pass
        self._apply_sidebar(self.width())
        last = self.settings.get("last_view")
        self.show_view(last if last in NAV_KEYS else "home")

    def _build_ui(self):
        root = QWidget()
        root.setObjectName("appRoot")
        root.setStyleSheet(f"QWidget#appRoot {{ background:{T.BG}; }}")
        self.setCentralWidget(root)
        rl = QHBoxLayout(root)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        self.sidebar = SideBar()
        rl.addWidget(self.sidebar)
        self.sidebar.link_guide.clicked.connect(self.show_guide)
        self.sidebar.link_about.clicked.connect(self.show_about)
        for key, b in self.sidebar.nav_buttons.items():
            b.clicked.connect(lambda _=False, k=key: self.show_view(k))
        self.stack = QStackedWidget()
        self.stack.setObjectName("pageStack")
        self.stack.setStyleSheet(f"QStackedWidget#pageStack {{ background:{T.BG}; border:none; }}")
        rl.addWidget(self.stack, 1)
        # 视图
        self.views["home"] = HomeView()
        self.views["lab"] = LabView()
        self.views["library"] = LibraryView()
        self.views["lesson"] = LessonView()
        self.views["practice"] = PracticeView()
        self.views["tools"] = ToolsView()
        for v in self.views.values():
            self.stack.addWidget(v)
            sig = getattr(v, "notify", None)
            if sig is not None:
                try:
                    sig.connect(self.notify)
                except Exception:
                    pass
        home: HomeView = self.views["home"]
        home.navigate.connect(self.show_view)
        home.quickPreset.connect(self._home_quick)
        home.saveWorkspace.connect(self.save_workspace_dialog)
        lab: LabView = self.views["lab"]
        lab.libraryRequested.connect(lambda: self.show_view("library"))
        lab.focusChanged.connect(self._on_lab_focus)
        library: LibraryView = self.views["library"]
        library.openLab.connect(self.open_lab_preset)
        library.openLesson.connect(self.open_lesson)
        lesson: LessonView = self.views["lesson"]
        lesson.back.connect(lambda: self.show_view("library"))
        lesson.openLab.connect(self.open_lab_preset)
        self.toast = T.Toast(root)
        self.toast.hide()
        # 环境变量优先级最高（自动测试/兼容模式）；否则应用上次在菜单里的选择。
        if not os.environ.get(RENDER_BACKEND_ENV):
            preference = self.settings.get("render_backend")
            if preference in ("cpu", "raster"):
                lab.set_render_backend("cpu")
            elif preference in ("gpu", "opengl") and lab.plot.backend != "opengl":
                lab.set_render_backend("gpu")

    def _build_menus(self):
        bar = self.menuBar()
        bar.setNativeMenuBar(False)
        bar.setStyleSheet(
            f"QMenuBar {{ background:{T.SURFACE}; color:{T.INK}; border-bottom:1px solid {T.BORDER}; padding:3px 7px; }}"
            f"QMenuBar::item {{ background:transparent; padding:5px 11px; border-radius:7px; }}"
            f"QMenuBar::item:selected {{ background:{T.ACCENT_SOFT}; color:{T.ACCENT_PRESS}; }}"
        )
        file_m = bar.addMenu("文件(&F)")
        self._action(file_m, "新建实验", QKeySequence("Ctrl+N"), self.new_experiment)
        self._action(file_m, "打开教学工作区…", QKeySequence("Ctrl+O"), self.open_workspace_dialog)
        self._action(file_m, "保存教学工作区…", QKeySequence("Ctrl+S"), self.save_workspace_dialog)
        file_m.addSeparator()
        self._action(file_m, "导出当前函数图像…", QKeySequence("Ctrl+E"), self.export_current_plot)
        self._action(file_m, "导出可打印试卷…", QKeySequence("Ctrl+Shift+E"), self.export_quiz)
        file_m.addSeparator()
        self._action(file_m, "退出", QKeySequence("Ctrl+Q"), self.close)
        wm = bar.addMenu("工作台(&W)")
        for i, key in enumerate(NAV_KEYS):
            self._action(wm, VIEW_TITLES[key], QKeySequence(f"Ctrl+{i + 1}"),
                         lambda checked=False, k=key: self.show_view(k))
        wm.addSeparator()
        self.gpu_action = self._action(wm, "GPU 加速看图", None, self._toggle_gpu_render)
        self.gpu_action.setCheckable(True)
        self.gpu_action.setChecked(self.views["lab"].plot.backend == "opengl")
        self.gpu_action.setStatusTip("实时函数图像优先交给显卡绘制；关闭后使用 CPU 兼容渲染")
        self._last_render_backend = self.views["lab"].plot.backend
        self.views["lab"].plot.backendChanged.connect(self._on_render_backend_changed)
        hm = bar.addMenu("帮助(&H)")
        self._action(hm, "使用指南", QKeySequence("F1"), self.show_guide)
        self._action(hm, "关于 67函数", None, self.show_about)

    def _action(self, menu: QMenu, text: str, shortcut, slot) -> QAction:
        act = QAction(text, self)
        if shortcut is not None:
            act.setShortcut(shortcut)
            act.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
        act.triggered.connect(slot)
        menu.addAction(act)
        return act

    def _toggle_gpu_render(self, checked: bool = False):
        """菜单切换实时看图后端；不改动当前函数、视窗或导出路径。"""
        lab = self.views["lab"]
        self._suppress_backend_notice = True
        try:
            if checked:
                ok = lab.set_render_backend("gpu")
                self.set_setting("render_backend", "gpu")
                if not ok:
                    self.notify("无法创建显卡看图视口，已使用 CPU 兼容渲染。", "warn")
                else:
                    self.notify("已请求 GPU 加速看图，正在验证 OpenGL 上下文…", "info")
            else:
                lab.set_render_backend("cpu")
                self.set_setting("render_backend", "cpu")
                self.notify("已切换为 CPU 兼容渲染；绘图与导出功能保持不变。", "info")
        finally:
            self._suppress_backend_notice = False
        self.gpu_action.setChecked(lab.plot.backend == "opengl")

    def _on_render_backend_changed(self):
        """只反映真实后端：GPU 上下文未通过自检时取消勾选并提示回退。"""
        if not hasattr(self, "gpu_action"):
            return
        lab = self.views.get("lab")
        if lab is None:
            return
        current = lab.plot.backend
        self.gpu_action.setChecked(current == "opengl")
        if (
            not self._suppress_backend_notice
            and self._last_render_backend == "opengl"
            and current == "raster"
            and os.environ.get(RENDER_BACKEND_ENV, "").strip().lower() not in ("cpu", "raster", "off", "0", "false", "software")
        ):
            self.notify("OpenGL 未通过硬件或绘制自检，已自动回退 CPU 兼容渲染。", "warn")
        self._last_render_backend = current

    # ----------------------------- 导航与通知 ----------------------------- #
    def show_view(self, key: str):
        if key not in self.views:
            return
        lab = self.views.get("lab")
        if key != "lab" and lab is not None and lab.focus_mode:
            lab.exit_focus()
        self.stack.setCurrentWidget(self.views[key])
        self.current_view = key
        active = "library" if key == "lesson" else key
        for k, b in self.sidebar.nav_buttons.items():
            b.setChecked(k == active)
        view = self.views[key]
        hook = getattr(view, "on_show", None)
        if callable(hook):
            try:
                hook()
            except Exception:
                pass
        if key == "home":
            try:
                view.relayout_now()
            except Exception:
                pass

    def _on_lab_focus(self, active: bool):
        """单独看图是同一主窗口里的专注布局，不创建新窗口。"""
        self.sidebar.setVisible(not active)
        self.menuBar().setVisible(not active)
        self._apply_sidebar(self.width())

    def _home_quick(self, preset):
        if preset == "default":
            self.new_experiment()
        else:
            self.open_lab_preset(preset)

    def new_experiment(self):
        self.views["lab"].new_experiment()
        self.show_view("lab")

    def open_lab_preset(self, preset):
        if isinstance(preset, str):
            from .curriculum import PRESET_BY_ID
            data = PRESET_BY_ID.get(preset)
            if data is None:
                self.notify("没有找到这个教学场景。", "warn")
                return
        else:
            data = preset
        self.show_view("lab")
        self.views["lab"].load_preset(data)

    def open_lesson(self, preset):
        if isinstance(preset, str):
            from .curriculum import PRESET_BY_ID
            data = PRESET_BY_ID.get(preset)
            if data is None:
                self.notify("没有找到这个教学场景。", "warn")
                return
        else:
            data = preset
        self.show_view("lesson")
        self.views["lesson"].load_preset(data)

    def export_current_plot(self):
        if self.current_view != "lab":
            self.notify("请先打开函数实验室，再导出当前函数图像。", "info")
            return
        self.views["lab"]._export_image_dialog()

    def export_quiz(self):
        self.views["practice"]._export_quiz_dialog()

    def notify(self, message, kind: str = "info"):
        if not message:
            return
        msg = str(message)
        if kind == "error" or any(word in msg for word in ("失败", "错误", "无法写入")):
            k = "error"
        elif kind == "warn":
            k = "warn"
        else:
            k = "ok"
        self.toast.show_message(msg, k, duration=3600 if k == "error" else 2800)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_sidebar(event.size().width())
        if hasattr(self, "toast") and self.toast.isVisible():
            self.toast.move(max(14, self.width() - self.toast.width() - 26),
                            max(14, self.height() - self.toast.height() - 24))

    def _apply_sidebar(self, width: int):
        compact = width < 1220
        if compact != self._compact_side:
            self._compact_side = compact
            self.sidebar.set_compact(compact)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            QTimer.singleShot(0, lambda: self._apply_sidebar(self.width()))

    # --------------------------- 工作区保存/读取 --------------------------- #
    def build_workspace(self) -> Dict:
        return {
            "app": "67函数",
            "kind": WORKSPACE_KIND,
            "version": WORKSPACE_VERSION,
            "saved_at": datetime.now().isoformat(timespec="seconds"),
            "lab": self.views["lab"].export_workspace(),
        }

    def save_workspace_to(self, path) -> Path:
        target = Path(path)
        target.write_text(json.dumps(self.build_workspace(), ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    def _initial_dialog_dir(self) -> str:
        try:
            if Path(self.dialog_dir).is_dir():
                return self.dialog_dir
        except Exception:
            pass
        docs = Path.home() / "Documents"
        return str(docs if docs.is_dir() else Path.home())

    def _remember_dir(self, filename) -> None:
        try:
            self.dialog_dir = str(Path(filename).resolve().parent)
            self.set_setting("dialog_dir", self.dialog_dir)
        except Exception:
            pass

    def save_workspace_dialog(self):
        lab = self.views["lab"]
        title = ""
        try:
            title = str(lab.export_workspace().get("title", ""))
        except Exception:
            pass
        name = safe_filename("67函数_" + (title or "函数教学工作区"))[:48] + ".json"
        path, _ = QFileDialog.getSaveFileName(
            self, "保存教学工作区", str(Path(self._initial_dialog_dir()) / name),
            "67函数工作区 (*.json);;所有文件 (*.*)"
        )
        if not path:
            return
        if not path.lower().endswith(".json"):
            path += ".json"
        try:
            self.save_workspace_to(path)
            self._remember_dir(path)
            self.notify("工作区已保存：" + Path(path).name)
        except Exception as exc:
            QMessageBox.critical(self, "保存失败", "工作区未能保存：\n" + str(exc))

    @staticmethod
    def _workspace_lab_data(data) -> Dict:
        if not isinstance(data, dict):
            raise ValueError("文件内容不是有效的工作区。")
        if data.get("kind") == WORKSPACE_KIND:
            if data.get("version") != WORKSPACE_VERSION:
                raise ValueError("工作区版本暂不支持。")
            lab = data.get("lab")
        elif data.get("kind") == "lab" or "exprs" in data:
            lab = data
        else:
            raise ValueError("这不是 67函数 保存的工作区文件。")
        if not isinstance(lab, dict):
            raise ValueError("工作区中缺少函数实验数据。")
        exprs = lab.get("exprs")
        if not isinstance(exprs, list) or len(exprs) > 4 or not all(e is None or isinstance(e, str) for e in exprs):
            raise ValueError("函数表达式的格式不正确。")
        return lab

    def load_workspace_from(self, path):
        target = Path(path)
        if target.stat().st_size > MAX_WORKSPACE_BYTES:
            raise ValueError("文件过大，不是有效的 67函数 工作区。")
        raw = target.read_text(encoding="utf-8-sig")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            raise ValueError("文件不是有效的 JSON，可能已损坏。") from None
        lab_data = self._workspace_lab_data(data)
        self.views["lab"].load_workspace(lab_data)
        self.show_view("lab")

    def open_workspace_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "打开教学工作区", self._initial_dialog_dir(),
            "67函数工作区 (*.json);;所有文件 (*.*)"
        )
        if not path:
            return
        try:
            self.load_workspace_from(path)
        except Exception as exc:
            QMessageBox.critical(self, "无法打开工作区",
                                 "请确认选择的是由 67函数 保存的工作区文件。\n\n" + str(exc))
            return
        self._remember_dir(path)
        self.notify("已打开工作区：" + Path(path).name)

    # ------------------------------ 指南 / 关于 ------------------------------ #
    def show_guide(self):
        if self._guide_dialog is not None:
            try:
                if self._guide_dialog.isVisible():
                    self._guide_dialog.raise_()
                    self._guide_dialog.activateWindow()
                    return
                self._guide_dialog.close()
            except RuntimeError:
                pass
        self._guide_dialog = GuideDialog(self)
        self._guide_dialog.show()
        try:
            self._guide_dialog.raise_()
        except Exception:
            pass

    def show_about(self):
        if self._about_dialog is not None:
            try:
                self._about_dialog.close()
            except RuntimeError:
                pass
        self._about_dialog = AboutDialog(self, on_guide=self.show_guide)
        self._about_dialog.exec()

    # ------------------------------- 关闭 ------------------------------- #
    def closeEvent(self, event):
        try:
            self.settings["geometry"] = bytes(self.saveGeometry().toBase64()).decode("ascii")
            self.settings["last_view"] = self.current_view if self.current_view in NAV_KEYS else "home"
            self._save_settings()
        except Exception:
            pass
        try:
            self.views["tools"].cleanup()
        except Exception:
            pass
        for dlg in (self._guide_dialog, self._about_dialog):
            if dlg is not None:
                try:
                    dlg.close()
                except Exception:
                    pass
        super().closeEvent(event)


def _enable_windows_identity():
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("67Function.Teacher.Aurora.2.2")
        except Exception:
            pass


def create_application(argv=None):
    """创建并配置 QApplication（高 DPI、字体、图标）。"""
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    _enable_windows_identity()
    app = QApplication(list(sys.argv if argv is None else argv))
    app.setApplicationName("67函数")
    app.setApplicationDisplayName(APP_TITLE)
    app.setApplicationVersion(T.VERSION)
    app.setOrganizationName("67函数")
    app.setWindowIcon(make_app_icon())
    app.setStyle("Fusion")
    T.setup_fonts(app)
    return app


def main() -> int:
    app = create_application()
    window = FunctionTeacherApp()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
