"""教学工作台首页（Qt）：问候、核心入口与快捷场景。"""
from __future__ import annotations

import datetime as _dt
import math
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt, Signal, QTimer
from PySide6.QtGui import QColor, QFontMetricsF, QLinearGradient, QPainter, QPainterPath, QPen, QBrush
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSizePolicy,
    QSpacerItem, QVBoxLayout, QWidget,
)

from . import qt_theme as T
from .qt_theme import AdaptiveRow, ClickableFrame, ResponsiveGrid, add_shadow, button, card, label


class HeroArt(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(290)
        self.setMaximumWidth(360)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        w, h = self.width(), self.height()
        if w < 40 or h < 40:
            return
        # 网格：低对比度的坐标纸
        p.setPen(QPen(QColor(255, 255, 255, 19), 1.0))
        for i in range(0, int(w) + 1, 30):
            p.drawLine(i, 0, i, h - 6)
        for j in range(6, int(h), 30):
            p.drawLine(0, j, w, j)
        # 坐标轴
        ay = h * 0.59
        ax = w * 0.46
        p.setPen(QPen(QColor("#91B6D2"), 1.5))
        p.drawLine(QPointF(2, ay), QPointF(w - 4, ay))
        p.drawLine(QPointF(ax, h - 8), QPointF(ax, 8))
        p.setBrush(QColor("#91B6D2"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon([QPointF(w - 2, ay), QPointF(w - 11, ay - 5), QPointF(w - 11, ay + 5)])
        p.drawPolygon([QPointF(ax, 5), QPointF(ax - 5, 13), QPointF(ax + 5, 13)])
        # 函数曲线
        pts = []
        for i in range(0, 141):
            t = i / 140.0
            x = t * w
            y = ay - 0.08 * h - 0.225 * h * math.sin(t * math.pi * 2.45 + 0.18) - 0.03 * h * math.sin(t * 3.7)
            pts.append(QPointF(x, y))
        path = QPainterPath(pts[0])
        for pt in pts[1:]:
            path.lineTo(pt)
        fill = QPainterPath(path)
        fill.lineTo(pts[-1].x(), h - 8)
        fill.lineTo(pts[0].x(), h - 8)
        fill.closeSubpath()
        grad = QLinearGradient(0, 20, 0, h)
        grad.setColorAt(0.0, QColor(239, 106, 58, 54))
        grad.setColorAt(1.0, QColor(239, 106, 58, 0))
        p.fillPath(fill, grad)
        pen = QPen(QColor(T.ACCENT), 4.2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        # 峰谷处的高光圆点
        for pt in (pts[25], pts[84]):
            p.setPen(QPen(QColor("#FFFFFF"), 2.4))
            p.setBrush(QColor(T.ACCENT))
            p.drawEllipse(pt, 5.8, 5.8)
        # 数学标签
        f = T.math(14.5, 500)
        f.setItalic(True)
        p.setFont(f)
        p.setPen(QColor("#EAF2FA"))
        p.drawText(QPointF(8, 24), "y = f(x)")
        p.end()


class HeroBanner(QFrame):
    labClicked = Signal()
    libraryClicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(286)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMaximumHeight(316)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(32, 24, 22, 26)
        outer.setSpacing(8)
        left = QVBoxLayout()
        left.setSpacing(8)
        eyebrow = label("67函数  /  教师教学台", 9.4, 700, "#FFBE9C")
        left.addWidget(eyebrow)
        title = label("让每一个函数，\n都被看见。", 29.0, 700, "#FFFFFF")
        title.setStyleSheet("color:#FFFFFF; line-height:118%;")
        title.setFont(T.ui(29.0, 700))
        left.addWidget(title)
        sub = label("把表达式、图像和课堂互动放进一个工作台，\n陪教师上好每一节函数课。", 10.6, 400, "#D7E3EF")
        sub.setStyleSheet("color:#D7E3EF;")
        left.addWidget(sub)
        left.addSpacing(5)
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.btn_lab = button("打开函数实验室  →", "primary", 46, 180)
        self.btn_lab.setStyleSheet(
            f"QPushButton {{ background:{T.ACCENT}; color:white; border:1.5px solid {T.ACCENT};"
            "border-radius:12px; padding:9px 19px; font-weight:700; }"
            f"QPushButton:hover {{ background:{T.ACCENT_HOVER}; border-color:{T.ACCENT_HOVER}; }}"
            f"QPushButton:pressed {{ background:{T.ACCENT_PRESS}; }}"
        )
        self.btn_library = button("浏览示例图库", "secondary", 46, 142)
        self.btn_library.setStyleSheet(
            "QPushButton { background:#F9FCFE; color:#17283F; border:1px solid #F9FCFE;"
            "border-radius:12px; padding:9px 19px; font-weight:700; }"
            "QPushButton:hover { background:#E7F0F8; border-color:#FFFFFF; }"
            "QPushButton:pressed { background:#D5E4F0; }"
            f"QPushButton:focus {{ border:2px solid #FFD3BD; }}"
        )
        self.btn_lab.clicked.connect(self.labClicked)
        self.btn_library.clicked.connect(self.libraryClicked)
        btn_row.addWidget(self.btn_lab)
        btn_row.addWidget(self.btn_library)
        btn_row.addStretch(1)
        left.addLayout(btn_row)
        outer.addLayout(left, 1)
        self.art = HeroArt()
        outer.addWidget(self.art, 0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # 窄屏为文字留出足够宽度，保留简洁的海军蓝底
        self.art.setVisible(event.size().width() >= 740)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, 20, 20)
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        g.setColorAt(0.0, QColor("#10213A"))
        g.setColorAt(0.58, QColor("#16314E"))
        g.setColorAt(1.0, QColor("#1C4560"))
        p.fillPath(path, g)
        # 右上角的柔光
        radial = QColor(61, 153, 180, 38)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(radial)
        p.drawEllipse(QPointF(r.right() - 52, r.top() - 28), 210, 180)
        p.end()


class FeatureCard(ClickableFrame):
    def __init__(self, glyph: str, title: str, desc: str, action: str, tone: str, soft: str, parent=None):
        super().__init__(parent)
        self.setObjectName("featureCard")
        self.setMinimumHeight(206)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(21, 19, 21, 18)
        lay.setSpacing(7)
        badge = QLabel(glyph)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setFixedSize(43, 43)
        badge.setFont(T.ui(19, 700, family="ui"))
        badge.setStyleSheet(f"background:{soft}; color:{tone}; border-radius:12px; padding-bottom:1px;")
        lay.addWidget(badge)
        lay.addSpacing(3)
        lay.addWidget(label(title, 13.2, 700, T.INK))
        body = label(desc, 9.7, 400, T.MUTED, wrap=True)
        body.setStyleSheet(f"color:{T.MUTED};")
        lay.addWidget(body)
        lay.addStretch(1)
        lay.addWidget(label(action + "  →", 9.5, 700, tone))


class HomeView(QWidget):
    navigate = Signal(str)
    quickPreset = Signal(str)
    saveWorkspace = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cards_ready = False
        self.setObjectName("homeView")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(self.scroll)
        content = QWidget()
        self.content = content
        self.root = QVBoxLayout(content)
        self.root.setContentsMargins(32, 26, 32, 24)
        self.root.setSpacing(18)
        self.scroll.setWidget(content)

        header = QHBoxLayout()
        header.setSpacing(14)
        greetings = QVBoxLayout()
        greetings.setSpacing(3)
        self.greeting = label("", 25.5, 700, T.INK)
        greetings.addWidget(self.greeting)
        self.date_label = label("", 9.8, 400, T.MUTED)
        greetings.addWidget(self.date_label)
        header.addLayout(greetings)
        header.addStretch(1)
        self.save_btn = button("保存工作区", "secondary", 42, 102)
        self.save_btn.clicked.connect(self.saveWorkspace)
        self.new_btn = button("＋ 新建实验", "dark", 42, 112)
        self.new_btn.clicked.connect(lambda: self.quickPreset.emit("default"))
        header.addWidget(self.save_btn)
        header.addWidget(self.new_btn)
        self.root.addLayout(header)

        self.hero = HeroBanner()
        self.hero.labClicked.connect(lambda: self.navigate.emit("lab"))
        self.hero.libraryClicked.connect(lambda: self.navigate.emit("library"))
        add_shadow(self.hero, 30, 8, 42)
        self.root.addWidget(self.hero)

        # 功能区标题
        sec = QHBoxLayout()
        sec.setSpacing(12)
        sec_title = QLabel("今天，从这里开始")
        sec_title.setObjectName("section")
        sec.addWidget(sec_title)
        sec_sub = label("四个工具，覆盖课前准备、课中探究与课后巩固", 9.8, 400, T.MUTED)
        sec.addWidget(sec_sub)
        sec.addStretch(1)
        self.root.addSpacing(2)
        self.root.addLayout(sec)

        self.cards = ResponsiveGrid((2, 4), threshold=880)
        features = [
            ("ƒ", "函数实验室", "输入表达式、拖动参数，实时观察图像和分析结果。", "打开实验室", T.ACCENT, T.ACCENT_SOFT, "lab"),
            ("▤", "示例图库", "12 个精选教学场景，含配套教案与探究问题。", "浏览图库", T.BLUE, T.BLUE_SOFT, "library"),
            ("✎", "随堂练习", "按板块生成随堂小测，即时反馈，支持打印导出。", "开始练习", T.TEAL, T.TEAL_SOFT, "practice"),
            ("◷", "课堂工具", "专注计时器，预设时长、暂停继续、到点提醒。", "打开工具", T.PURPLE, T.PURPLE_SOFT, "tools"),
        ]
        self.feature_cards = []
        for glyph, title, desc, action, tone, soft, view in features:
            fc = FeatureCard(glyph, title, desc, action, tone, soft)
            fc.clicked.connect(lambda v=view: self.navigate.emit(v))
            self.cards.add_widget(fc)
            self.feature_cards.append(fc)
        self.root.addWidget(self.cards)

        self.bottom = AdaptiveRow(threshold=900, spacing=16)
        self.quick = self._build_quick()
        self.flow = self._build_flow()
        self.bottom.add_widget(self.quick, 2)
        self.bottom.add_widget(self.flow, 1)
        self.root.addWidget(self.bottom)
        self.root.addStretch(1)
        self._apply_compact(False)
        self._cards_ready = True
        self.refresh_greeting()
        self._clock = QTimer(self)
        self._clock.setInterval(60000)
        self._clock.timeout.connect(self.refresh_greeting)
        self._clock.start()

    def _build_quick(self) -> QFrame:
        f, lay = card(20, 10)
        lay.addWidget(label("一键进入 · 常用课堂场景", 12, 700))
        lay.addWidget(label("选一个常用函数，直接带入函数实验室，立刻拖动参数观察变化。", 9.5, 400, T.MUTED, wrap=True))
        row = QHBoxLayout()
        row.setSpacing(8)
        for text, pid in [("二次函数 · 顶点式", "quadratic"), ("正弦型函数", "sine"), ("指数函数", "exponential")]:
            b = button(text, "secondary", 40)
            b.setStyleSheet(
                f"QPushButton {{ background:{T.SURFACE}; border:1px solid {T.BORDER}; color:{T.INK}; font-weight:600; }}"
                f"QPushButton:hover {{ border-color:{T.ACCENT}; color:{T.ACCENT_PRESS}; background:{T.ACCENT_SOFT_2}; }}"
            )
            b.clicked.connect(lambda _=False, p=pid: self.quickPreset.emit(p))
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        return f

    def _build_flow(self) -> QFrame:
        f, lay = card(20, 8)
        lay.addWidget(label("一节函数课的建议流程", 12, 700))
        steps = [
            ("1", "选示例，带学生观察图像"),
            ("2", "调参数，用问题串引导说理"),
            ("3", "做练习，即时反馈巩固理解"),
        ]
        for n, text in steps:
            row = QHBoxLayout()
            row.setSpacing(9)
            num = QLabel(n)
            num.setFixedSize(22, 22)
            num.setAlignment(Qt.AlignmentFlag.AlignCenter)
            num.setFont(T.num(9.2, 700))
            num.setStyleSheet(f"background:{T.ACCENT_SOFT}; color:{T.ACCENT_PRESS}; border-radius:6px;")
            row.addWidget(num)
            row.addWidget(label(text, 9.4, 400, T.INK_2))
            row.addStretch(1)
            lay.addLayout(row)
        return f

    def refresh_greeting(self):
        now = _dt.datetime.now()
        h = now.hour
        if h < 6:
            prefix = "夜深了"
        elif h < 12:
            prefix = "上午好"
        elif h < 18:
            prefix = "下午好"
        else:
            prefix = "晚上好"
        self.greeting.setText(f"{prefix}，老师")
        weekdays = "一二三四五六日"
        self.date_label.setText(
            f"{now.year}年{now.month}月{now.day}日 · 星期{weekdays[now.weekday()]}    ｜    愿今天的函数课，清晰又有趣。"
        )

    def _apply_compact(self, compact: bool):
        m = 22 if compact else 32
        self.root.setContentsMargins(m, 20 if compact else 26, m, 22)
        self.root.setSpacing(14 if compact else 18)
        self.hero.setMinimumHeight(254 if compact else 286)
        self.hero.setMaximumHeight(274 if compact else 316)
        self.hero.layout().setContentsMargins(26 if compact else 32, 20 if compact else 24, 22 if compact else 24, 22 if compact else 26)

    def on_show(self):
        self.refresh_greeting()
        # 延迟到布局稳定后重算响应式布局
        QTimer.singleShot(0, lambda: self.cards._relayout(self.cards.width()))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        compact = event.size().width() < 960
        if hasattr(self, "_compact_now") and compact == self._compact_now:
            return
        self._compact_now = compact
        if self._cards_ready:
            self._apply_compact(compact)
