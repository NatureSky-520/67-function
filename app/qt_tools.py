"""课堂工具 · Aurora：仅保留专注计时器（随机点名与分组已按需求移除）。"""
from __future__ import annotations

import math
from typing import Optional

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QConicalGradient, QFont, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import (
    QApplication, QBoxLayout, QButtonGroup, QFrame, QHBoxLayout, QLabel,
    QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

from . import qt_theme as T
from .qt_theme import button, card, label, pill


class TimerDial(QWidget):
    """矢量自绘的倒计时圆环：随窗口缩放仍保持平滑。"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.remaining_ms = 300_000.0
        self.total_ms = 300_000.0
        self.state = "idle"
        self.setMinimumSize(238, 238)
        self.setMaximumSize(300, 300)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setAccessibleName("专注计时器倒计时显示屏")

    def set_time(self, remaining_ms: float, total_ms: float, state: str):
        self.remaining_ms = max(0.0, remaining_ms)
        self.total_ms = max(1.0, total_ms)
        self.state = state
        self.update()

    def _seconds(self) -> int:
        return int(math.ceil(max(0.0, self.remaining_ms) / 1000.0 - 1e-9))

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        side = min(self.width(), self.height())
        cx, cy = self.width() / 2.0, self.height() / 2.0
        ring = QRectF(cx - side / 2 + 15, cy - side / 2 + 15, side - 30, side - 30)
        # 内盘
        inner = QRadialGradient(QPointF(cx - side * 0.15, cy - side * 0.18), side * 0.62)
        if self.state == "finished":
            inner.setColorAt(0.0, QColor("#F1FBF7"))
            inner.setColorAt(1.0, QColor(T.SUCCESS_SOFT))
            main, accent = QColor(T.SUCCESS), QColor("#4DB8A1")
        elif self.state == "paused":
            inner.setColorAt(0.0, QColor("#FFFCF4"))
            inner.setColorAt(1.0, QColor("#FFF3DB"))
            main, accent = QColor("#CE7B19"), QColor("#F1B553")
        elif self.state == "running":
            inner.setColorAt(0.0, QColor("#FFFDF8"))
            inner.setColorAt(1.0, QColor("#FFF0E6"))
            main, accent = QColor(T.ACCENT), QColor("#FFA060")
        else:
            inner.setColorAt(0.0, QColor("#FFFFFF"))
            inner.setColorAt(1.0, QColor(T.ACCENT_SOFT_2))
            main, accent = QColor("#F29A76"), QColor("#FFC3A6")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(inner)
        p.drawEllipse(ring.adjusted(12, 12, -12, -12))
        # 底轨
        track_w = max(11.0, side * 0.045)
        track_pen = QPen(QColor("#ECE4D8"), track_w)
        track_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(track_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(ring.adjusted(track_w / 2, track_w / 2, -track_w / 2, -track_w / 2), 90 * 16, -360 * 16)
        # 进度：从顶部顺时针减少，颜色为顺滑的渐变
        rem = max(0.0, min(1.0, self.remaining_ms / self.total_ms))
        if self.state == "idle":
            visible = 1.0
        elif self.state == "finished":
            visible = 1.0
        else:
            visible = rem
        if visible > 0.0005:
            grad = QConicalGradient(QPointF(cx, cy), 90.0)
            grad.setColorAt(0.0, accent)
            grad.setColorAt(0.45, main)
            grad.setColorAt(1.0, accent)
            pen = QPen(grad, track_w)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            rect = ring.adjusted(track_w / 2, track_w / 2, -track_w / 2, -track_w / 2)
            span = -int(round(360 * 16 * visible))
            if self.state == "finished":
                pen = QPen(main, track_w)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                p.setPen(pen)
            p.drawArc(rect, 90 * 16, span)
            # 进度端点的白色小圆点，增强触屏可读性
            if self.state not in ("idle", "finished") and visible > 0.015:
                theta = math.radians(90.0 - 360.0 * visible)
                mid_r = rect.width() / 2
                ex = cx + math.cos(theta) * mid_r
                ey = cy - math.sin(theta) * mid_r
                p.setPen(QPen(QColor("#FFFFFF"), 2.2))
                p.setBrush(main)
                p.drawEllipse(QPointF(ex, ey), track_w * 0.48, track_w * 0.48)
        # 数字
        seconds = self._seconds()
        text = f"{seconds // 60:02d}:{seconds % 60:02d}"
        f = QFont(T.font_family("num"))
        f.setPixelSize(max(40, int(side * 0.235)))
        f.setWeight(QFont.Weight(700))
        f.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
        f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
        p.setFont(f)
        p.setPen(main)
        p.drawText(QRectF(cx - side * 0.37, cy - side * 0.17, side * 0.74, side * 0.27),
                   Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, text)
        # 小状态文案
        captions = {"idle": "准备就绪", "running": "专注进行中", "paused": "已暂停", "finished": "时间到！"}
        small = T.ui(max(9.0, side * 0.038), 500)
        p.setFont(small)
        p.setPen(QColor(T.MUTED) if self.state != "finished" else QColor(T.SUCCESS))
        p.drawText(QRectF(cx - side * 0.32, cy + side * 0.14, side * 0.64, side * 0.14),
                   Qt.AlignmentFlag.AlignCenter, ("●  " if self.state == "running" else "") + captions.get(self.state, ""))
        # 上方的量角小刻度点缀
        p.setFont(T.ui(max(7.6, side * 0.031), 600))
        p.setPen(QColor("#A49785"))
        p.drawText(QRectF(cx - 55, cy - side * 0.28, 110, 20), Qt.AlignmentFlag.AlignCenter, "FOCUS  /  专注")
        p.end()


class ToolsView(QWidget):
    """教师课堂工具页：专注计时器。"""
    notify = Signal(str)

    PRESETS = ((1, "1 分钟"), (3, "3 分钟"), (5, "5 分钟"), (10, "10 分钟"))

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("toolsView")
        self.total_seconds = 5 * 60
        self.remaining_ms = float(self.total_seconds * 1000)
        self.state = "idle"
        self._stacked: Optional[bool] = None
        self._compact: Optional[bool] = None
        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(100)
        self._tick_timer.timeout.connect(self._tick)
        self._clock = QElapsedTimer()
        self._build_ui()
        self._sync_ui()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(self.scroll)
        self.content = QWidget()
        self.root = QVBoxLayout(self.content)
        self.root.setContentsMargins(28, 22, 28, 24)
        self.root.setSpacing(14)
        self.scroll.setWidget(self.content)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        self.title_label = label("课堂工具", 25.5, 700, T.INK)
        titles.addWidget(self.title_label)
        self.subtitle = label("专注计时器——给讨论、练习或小测留一段不被打扰的时间。", 9.7, 400, T.MUTED, wrap=True)
        titles.addWidget(self.subtitle)
        header.addLayout(titles, 1)
        self.top_pill = pill("专注计时 · 即开即用", T.ACCENT_SOFT, T.ACCENT_PRESS, 8.8)
        header.addWidget(self.top_pill, alignment=Qt.AlignmentFlag.AlignTop)
        self.root.addLayout(header)
        self.root.addStretch(1)

        # 主卡外壳：设定最大宽度，自适应居中
        self.shell = QWidget()
        self.shell.setMaximumWidth(1000)
        self.shell.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        shell_lay = QHBoxLayout(self.shell)
        shell_lay.setContentsMargins(0, 0, 0, 0)
        shell_lay.addStretch(1)
        self.card, self.card_layout = card(0, 0)
        self.card.setStyleSheet(
            f"QFrame#card {{ background:{T.SURFACE}; border:1px solid {T.BORDER}; border-radius:22px; }}"
        )
        self.card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        self.card.setMaximumWidth(940)
        self.card_layout.setContentsMargins(30, 26, 30, 26)
        self.card_layout.setSpacing(14)
        shell_lay.addWidget(self.card, 1)
        shell_lay.addStretch(1)
        self.root.addWidget(self.shell, 0, Qt.AlignmentFlag.AlignHCenter)
        self.root.addStretch(2)

        self.body = QWidget()
        self.body_layout = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(26)
        self.body.setLayout(self.body_layout)
        self.card_layout.addWidget(self.body)

        self.dial_col = QWidget()
        self.dial_col_layout = QVBoxLayout(self.dial_col)
        self.dial_col_layout.setContentsMargins(0, 0, 0, 0)
        self.dial_col_layout.setSpacing(0)
        self.dial_col_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.dial = TimerDial()
        self.dial.setFixedSize(276, 276)
        self.dial_col_layout.addWidget(self.dial, 0, Qt.AlignmentFlag.AlignCenter)
        self.body_layout.addWidget(self.dial_col, 0, Qt.AlignmentFlag.AlignVCenter)

        self.controls = QWidget()
        self.controls.setMinimumWidth(320)
        self.controls_layout = QVBoxLayout(self.controls)
        self.controls_layout.setContentsMargins(0, 0, 0, 0)
        self.controls_layout.setSpacing(10)
        self.body_layout.addWidget(self.controls, 1)

        head = QHBoxLayout()
        head.setSpacing(8)
        self.card_title = label("专注计时器", 17.5, 700, T.INK)
        head.addWidget(self.card_title)
        head.addStretch(1)
        self.state_pill = pill("准备就绪", T.ACCENT_SOFT, T.ACCENT_PRESS, 8.8)
        head.addWidget(self.state_pill)
        self.controls_layout.addLayout(head)
        self.message = label("点击「开始计时」进入专注时刻", 9.7, 400, T.MUTED, wrap=True)
        self.controls_layout.addWidget(self.message)
        self.controls_layout.addSpacing(2)
        self.time_hint = label("当前时长  05:00", 9.4, 600, T.INK_2)
        self.controls_layout.addWidget(self.time_hint)

        presets_label = label("选择时长", 9.0, 600, T.MUTED)
        self.controls_layout.addWidget(presets_label)
        self.preset_group = QButtonGroup(self)
        self.preset_group.setExclusive(True)
        self.preset_buttons = {}
        row = QHBoxLayout()
        row.setSpacing(7)
        for minutes, text in self.PRESETS:
            b = button(text, "chip", 42)
            b.setCheckable(True)
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            b.setFont(T.ui(9.6, 600))
            b.setMinimumWidth(0)
            b.setAccessibleName(f"计时 {minutes} 分钟")
            b.clicked.connect(lambda _=False, m=minutes: self._choose_preset(m))
            self.preset_group.addButton(b)
            self.preset_buttons[minutes] = b
            row.addWidget(b, 1)
        self.controls_layout.addLayout(row)
        step_row = QHBoxLayout()
        step_row.setSpacing(7)
        self.minus_btn = button("− 1 分钟", "secondary", 38, 96)
        self.plus_btn = button("＋ 1 分钟", "secondary", 38, 96)
        self.minus_btn.setFont(T.ui(9.5, 500))
        self.plus_btn.setFont(T.ui(9.5, 500))
        self.minus_btn.clicked.connect(lambda: self._adjust(-60))
        self.plus_btn.clicked.connect(lambda: self._adjust(60))
        step_row.addWidget(self.minus_btn)
        step_row.addWidget(self.plus_btn)
        step_row.addStretch(1)
        self.ring_hint = label("到点响铃提醒", 8.8, 400, T.FAINT)
        step_row.addWidget(self.ring_hint)
        self.controls_layout.addLayout(step_row)
        self.controls_layout.addSpacing(2)
        self.start_btn = button("开始计时", "primary", 52)
        self.start_btn.setFont(T.ui(11.4, 700))
        self.start_btn.clicked.connect(self.toggle_timer)
        self.controls_layout.addWidget(self.start_btn)
        self.reset_btn = button("重置计时", "secondary", 44)
        self.reset_btn.clicked.connect(self.reset_timer)
        self.controls_layout.addWidget(self.reset_btn)
        self.footnote = label("可随时暂停；返回本页计时仍会继续。到点后可再练一轮。", 8.6, 400, T.MUTED, wrap=True)
        self.controls_layout.addWidget(self.footnote)

    # ----------------------- 计时逻辑 -----------------------
    def _choose_preset(self, minutes: int):
        self._stop_ticks()
        self.state = "idle"
        self.total_seconds = minutes * 60
        self.remaining_ms = float(self.total_seconds * 1000)
        for m, b in self.preset_buttons.items():
            b.setChecked(m == minutes)
        self._sync_ui()

    def _adjust(self, delta: int):
        self._stop_ticks()
        self.state = "idle"
        self.total_seconds = max(60, min(99 * 60, self.total_seconds + delta))
        self.remaining_ms = float(self.total_seconds * 1000)
        self.preset_group.setExclusive(False)
        for b in self.preset_buttons.values():
            b.setChecked(False)
        self.preset_group.setExclusive(True)
        self._sync_ui()

    def _stop_ticks(self):
        self._tick_timer.stop()
        if self._clock.isValid():
            try:
                self._clock.invalidate()
            except Exception:
                pass

    def toggle_timer(self):
        if self.state == "running":
            self._tick()
            self.state = "paused"
            self._stop_ticks()
            self._sync_ui()
            return
        if self.state == "finished":
            self.remaining_ms = float(self.total_seconds * 1000)
        if self.state in ("idle", "paused", "finished"):
            self.state = "running"
            self._clock.restart()
            self._tick_timer.start()
            self._sync_ui()

    def reset_timer(self):
        self._stop_ticks()
        self.state = "idle"
        self.remaining_ms = float(self.total_seconds * 1000)
        self._sync_ui()

    def _tick(self):
        if self.state != "running":
            return
        elapsed = self._clock.restart()
        self.remaining_ms = max(0.0, self.remaining_ms - elapsed)
        if self.remaining_ms <= 0.5:
            self.remaining_ms = 0.0
            self.state = "finished"
            self._stop_ticks()
            self._sync_ui()
            try:
                QApplication.beep()
            except Exception:
                pass
            self.notify.emit("计时结束！可以进入下一环节了。")
            return
        self._sync_ui()

    def _seconds(self) -> int:
        return int(math.ceil(max(0.0, self.remaining_ms) / 1000.0 - 1e-9))

    def time_text(self) -> str:
        s = self._seconds()
        return f"{s // 60:02d}:{s % 60:02d}"

    def _style_state_pill(self, text: str, bg: str, fg: str):
        self.state_pill.setText(text)
        self.state_pill.setStyleSheet(f"background:{bg};color:{fg};border-radius:11px;padding:4px 10px;font-weight:600;font-size:8.8pt;")

    def _sync_ui(self):
        st = self.state
        self.dial.set_time(self.remaining_ms, float(self.total_seconds * 1000), st)
        if st == "idle":
            self._style_state_pill("准备就绪", T.ACCENT_SOFT, T.ACCENT_PRESS)
            self.message.setText("点击「开始计时」进入专注时刻")
            self.start_btn.setText("开始计时")
            self.start_btn.setProperty("variant", "primary")
            self.card_title.setText("专注计时器")
        elif st == "running":
            self._style_state_pill("专注中", T.ACCENT_SOFT, T.ACCENT_PRESS)
            self.message.setText("保持专注，剩下一小段时间；需要时可暂停休息。")
            self.start_btn.setText("暂停计时")
            self.start_btn.setProperty("variant", "soft")
            self.card_title.setText("正在专注")
        elif st == "paused":
            self._style_state_pill("已暂停", "#FFF0D5", "#A96312")
            self.message.setText("计时已暂停。准备好后，从剩余时间继续。")
            self.start_btn.setText("继续计时")
            self.start_btn.setProperty("variant", "primary")
            self.card_title.setText("稍作暂停")
        else:
            self._style_state_pill("时间到", T.SUCCESS_SOFT, T.SUCCESS)
            self.message.setText("时间到！可以继续讲解，或重置后再来一轮。")
            self.start_btn.setText("再来一轮")
            self.start_btn.setProperty("variant", "primary")
            self.card_title.setText("专注完成")
        self.start_btn.style().unpolish(self.start_btn)
        self.start_btn.style().polish(self.start_btn)
        # 预设与加减按钮仅在空闲时可编辑，避免误触改变正在进行的倒计时。
        idle = st == "idle"
        for m, b in self.preset_buttons.items():
            b.setEnabled(idle)
            b.setChecked(idle and m == self.total_seconds // 60 and self.total_seconds % 60 == 0)
        self.minus_btn.setEnabled(idle and self.total_seconds > 60)
        self.plus_btn.setEnabled(idle and self.total_seconds < 99 * 60)
        self.reset_btn.setEnabled(st != "idle" or self._seconds() != self.total_seconds)
        self.time_hint.setText(f"当前时长  {int(self.total_seconds // 60):02d}:{int(self.total_seconds % 60):02d}")
        self.dial.update()

    def on_show(self):
        self.scroll.verticalScrollBar().setValue(0)

    # ----------------------- 响应式 -----------------------
    def resizeEvent(self, event):
        super().resizeEvent(event)
        w = event.size().width()
        stacked = w < 850
        if stacked != self._stacked:
            self._stacked = stacked
            self.body_layout.setDirection(QBoxLayout.Direction.TopToBottom if stacked else QBoxLayout.Direction.LeftToRight)
            self.body_layout.setSpacing(12 if stacked else 26)
            self.card_layout.setContentsMargins(20 if stacked else 30, 20 if stacked else 26, 20 if stacked else 30, 22 if stacked else 26)
            self.dial.setFixedSize(228 if stacked else 276, 228 if stacked else 276)
            self.controls.setMinimumWidth(0)
            self.body_layout.setAlignment(self.dial_col, Qt.AlignmentFlag.AlignHCenter if stacked else Qt.AlignmentFlag.AlignVCenter)
        compact = w < 960
        if compact != self._compact:
            self._compact = compact
            m = 22 if compact else 28
            self.root.setContentsMargins(m, 18 if compact else 22, m, 22)
            self.title_label.setFont(T.ui(22 if compact else 25.5, 700))
            self.subtitle.setFont(T.ui(9.2 if compact else 9.7, 400))
            self.card_title.setFont(T.ui(16 if compact else 17.5, 700))
            self.footnote.setVisible(not compact)
            self.ring_hint.setVisible(not compact)
        # 大屏时卡片在标题下方至底部之间居中，小屏自然滚动
        self.shell.setMaximumWidth(1000)

    def cleanup(self):
        self._tick_timer.stop()


ToolsView.PRESETS = ((1, "1 分钟"), (3, "3 分钟"), (5, "5 分钟"), (10, "10 分钟"))

