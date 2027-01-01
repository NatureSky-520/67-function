"""函数实验室：多函数绘图、参数滑块、数值分析与高清导出（Qt）。"""
from __future__ import annotations

import copy
import math
import random
from pathlib import Path
from typing import Dict, List, Optional

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QKeySequence, QPainter, QPen, QShortcut
from PySide6.QtSvg import QSvgGenerator
from PySide6.QtWidgets import (
    QBoxLayout, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QScrollArea, QSizePolicy, QSlider, QVBoxLayout, QWidget,
)

from . import qt_theme as T
from .curriculum import PRESETS, PRESET_BY_ID
from .math_engine import ExpressionError, analyze_function, evaluate, format_number, function_needs, parse_expression
from .qt_plot import PlotCanvas, default_view
from .qt_theme import button, card, hline, label, pill


SLOT_COUNT = 4
SLOT_NAMES = ["f₁(x)", "f₂(x)", "f₃(x)", "f₄(x)"]
SLOT_SHORT = ["f₁", "f₂", "f₃", "f₄"]
DEFAULT_EXPR = "a*sin(b*x + c) + d"
PARAM_NAMES = ("a", "b", "c", "d")
PARAM_META = {"a": (-3.0, 3.0), "b": (-3.0, 3.0), "c": (-3.1, 3.1), "d": (-3.0, 3.0)}
PARAM_ROLES = {
    "quadratic": {"a": "开口方向与宽窄", "c": "顶点的横坐标", "d": "顶点的纵坐标"},
    "reciprocal": {"a": "比例系数"},
    "absolute": {"a": "开口方向与斜率", "c": "顶点横坐标", "d": "顶点纵坐标"},
    "cubic": {"a": "三次项系数"},
    "sine": {"a": "振幅 / 纵向伸缩", "b": "频率 / 横向伸缩", "c": "左右平移（初相）", "d": "上下平移（平衡位置）"},
    "logarithm": {"a": "纵向伸缩（可为负）", "d": "上下平移"},
    "power": {"a": "幂指数"},
}
PARAM_HINTS = {
    "quadratic": "a ≠ 0 时才是二次函数；a 的正负决定抛物线的开口方向。",
    "reciprocal": "a 的正负决定双曲线所在的象限；a 不能为 0。",
    "absolute": "a 的符号决定 V 形开口方向，|a| 影响开口宽窄。",
    "cubic": "a 改变三次项系数：它会影响极值点的个数与图像的陡峭程度。",
    "sine": "a、b 取负数会翻转图像；b = 0 时函数不再具有周期性。",
    "logarithm": "对数函数的真数必须大于 0；参数改变时注意图像的位置与伸缩。",
    "power": "幂函数 y = xᵃ 的定义域随 a 的取值而变化，试比较整数、分数与负数。",
}
DEFAULT_HINT = "拖动滑块，观察参数变化怎样影响图像；也可以直接在左侧修改表达式。"
EXP_FIELDS = "支持 + − × ÷、乘方 ^、括号与隐式乘法；函数如 sin(x)、cos(x)、sqrt(x)、abs(x)、ln(x)、exp(x)；常量 π 可写作 pi。"


def _fmt(value: float, digits: int = 2) -> str:
    try:
        return format_number(value, digits).replace("-", "−")
    except Exception:
        return str(value).replace("-", "−")


class LabView(QWidget):
    libraryRequested = Signal()
    notify = Signal(str)
    requestPractice = Signal()
    focusChanged = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("labView")
        self._loading = False
        self._stacked: Optional[bool] = None
        self._compact: Optional[bool] = None
        self.slots: List[dict] = [
            {"expr": DEFAULT_EXPR if i == 0 else "", "visible": i == 0, "tree": None, "error": ""}
            for i in range(SLOT_COUNT)
        ]
        self.params: Dict[str, float] = {"a": 1.5, "b": 1.0, "c": 0.0, "d": 0.5}
        self.param_defaults: Dict[str, float] = dict(self.params)
        self.home_view: Dict[str, float] = default_view()
        self.view: Dict[str, float] = default_view()
        self.active = 0
        self.source_preset: Optional[str] = None
        self.source_title = ""
        self._param_widgets: Dict[str, dict] = {}
        self._roles: Dict[str, str] = {}
        self._param_names_shown: tuple = ()
        self._edit_widgets: Dict[int, QLineEdit] = {}
        self._row_buttons: Dict[int, dict] = {}
        self._focus_mode = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(self.scroll)
        self.content = QWidget()
        self.root = QVBoxLayout(self.content)
        self.root.setContentsMargins(28, 22, 28, 22)
        self.root.setSpacing(12)
        self.scroll.setWidget(self.content)
        self.content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        # 页眉
        # 单独看图时只需隐藏这一整个页眉容器，不影响其余页面或窗口状态。
        self.header_widget = QWidget()
        header = QHBoxLayout(self.header_widget)
        self.header_layout = header
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        self.title_label = label("函数实验室", 25.5, 700, T.INK)
        # 标题只占用自身高度。否则在 QScrollArea 中，QLabel 默认的纵向
        # Preferred 策略会吞掉大窗口的额外高度，把主图和表达式卡片隔开。
        self.title_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        titles.addWidget(self.title_label)
        self.subtitle = label("把表达式、参数与图像放在一起，让抽象的函数关系变得看得见。", 9.7, 400, T.MUTED)
        self.subtitle.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        titles.addWidget(self.subtitle)
        header.addLayout(titles, 1)
        self.lib_btn = button("图库示例", "secondary", 40, 80)
        self.random_btn = button("随机出图", "soft", 40, 84)
        self.export_btn = button("导出图像", "dark", 40, 92)
        self.reset_btn = button("重置", "ghost", 40, 58)
        self.focus_btn = button("单独看图", "primary", 40, 92)
        self.lib_btn.clicked.connect(self.libraryRequested)
        self.random_btn.clicked.connect(self._random_preset)
        self.export_btn.clicked.connect(self._export_image_dialog)
        self.reset_btn.clicked.connect(self._reset_all)
        self.focus_btn.clicked.connect(self.enter_focus)
        self.focus_btn.setToolTip("隐藏编辑面板和侧栏，只保留当前函数图像（Esc 退出）")
        self.focus_btn.setAccessibleName("单独查看函数图像")
        for b in (self.lib_btn, self.random_btn, self.export_btn, self.reset_btn, self.focus_btn):
            header.addWidget(b, alignment=Qt.AlignmentFlag.AlignVCenter)
        self.root.addWidget(self.header_widget)

        self.body = QWidget()
        self.body_layout = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(16)
        self.body.setLayout(self.body_layout)
        self.body.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        # 窗口最大化 / 宽屏时，页眉保持紧凑，剩余高度优先分配给主图。
        self.root.addWidget(self.body, 1)
        self.left = QWidget()
        self.left.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.left_layout = QVBoxLayout(self.left)
        self.left_layout.setContentsMargins(0, 0, 0, 0)
        self.left_layout.setSpacing(14)
        self.body_layout.addWidget(self.left, 1)
        self._build_plot_card()
        self._build_expression_card()
        self.right = QWidget()
        self.right_layout = QVBoxLayout(self.right)
        self.right_layout.setContentsMargins(0, 0, 0, 0)
        self.right_layout.setSpacing(14)
        self.body_layout.addWidget(self.right, 0)
        # 宽屏下右侧栏保持与主图顶部对齐，留白只出现在下方。
        self.body_layout.setAlignment(self.right, Qt.AlignmentFlag.AlignTop)
        self._build_parameter_card()
        self._build_analysis_card()
        self.right_layout.addStretch(1)

        self._edit_timer = QTimer(self)
        self._edit_timer.setSingleShot(True)
        self._edit_timer.timeout.connect(self._commit_edits)
        self._analysis_timer = QTimer(self)
        self._analysis_timer.setSingleShot(True)
        self._analysis_timer.timeout.connect(self._update_analysis)
        self._focus_shortcut = QShortcut(QKeySequence("Esc"), self)
        self._focus_shortcut.setContext(Qt.ShortcutContext.WindowShortcut)
        self._focus_shortcut.setEnabled(False)
        self._focus_shortcut.activated.connect(self.exit_focus)
        self.load_preset(PRESET_BY_ID.get("sine", PRESETS[0]))

    # ======================= UI 构建 =======================
    def _build_plot_card(self):
        f, lay = card(16, 7)
        # 主图是实验室的主角：横向、纵向都允许伸展，由布局吸收大屏余量。
        f.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        top = QHBoxLayout()
        top.setSpacing(8)
        title = label("函数图像", 13.5, 700, T.INK)
        title.setStyleSheet(f"color:{T.INK}; background:transparent;")
        top.addWidget(title)
        self.active_legend = QLabel("● f₁(x)")
        self.active_legend.setFont(T.ui(9.2, 700))
        self.active_legend.setStyleSheet(f"color:{T.ACCENT}; background:transparent;")
        top.addWidget(self.active_legend)
        # 屏幕看图默认使用 OpenGL 硬件栅格化；这里一眼标明实际运行的后端。
        self.render_badge = QLabel("")
        self.render_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.render_badge.setFont(T.ui(8.1, 600))
        top.addWidget(self.render_badge, alignment=Qt.AlignmentFlag.AlignVCenter)
        top.addStretch(1)
        self.plot_hint = label("拖动平移 · 滚轮缩放 · 双击复位", 8.5, 400, T.MUTED)
        self.plot_hint.setStyleSheet(f"color:{T.MUTED}; background:transparent;")
        top.addWidget(self.plot_hint)
        # 专注模式下的退出入口就放在画图卡片上，不依赖被隐藏的页眉/侧栏。
        self.focus_exit_btn = button("退出看图  Esc", "secondary", 30, 112)
        self.focus_exit_btn.setToolTip("返回表达式、参数与分析面板（Esc）")
        self.focus_exit_btn.clicked.connect(self.exit_focus)
        self.focus_exit_btn.hide()
        top.addWidget(self.focus_exit_btn, alignment=Qt.AlignmentFlag.AlignVCenter)
        lay.addLayout(top)
        self.plot = PlotCanvas()
        self.plot.setMinimumHeight(356)
        self.plot.backendChanged.connect(self._sync_render_badge)
        self._sync_render_badge()
        lay.addWidget(self.plot, 1)
        self.plot_card = f
        self.left_layout.addWidget(f, 1)

    def _sync_render_badge(self) -> None:
        """把真实后端状态写到画图卡片上；GPU 初始化中不提前宣称已加速。"""
        if not hasattr(self, "render_badge") or not hasattr(self, "plot"):
            return
        on = self.plot.backend == "opengl"
        pending = on and not self.plot.gpu_identity
        if pending:
            text, bg, fg = "GPU 初始化中…", T.SURFACE_2, T.MUTED
        elif on:
            text, bg, fg = "● GPU 加速", T.ACCENT_SOFT, T.ACCENT_PRESS
        else:
            text, bg, fg = "CPU 渲染", T.SURFACE_2, T.MUTED
        self.render_badge.setText(text)
        self.render_badge.setStyleSheet(
            f"QLabel {{ color:{fg}; background:{bg}; border:1px solid {T.BORDER}; "
            "border-radius:11px; padding:3px 9px; }"
        )
        self.render_badge.setToolTip(self.plot.backend_tooltip)
        self.render_badge.setAccessibleName(f"函数图像渲染后端：{text}")

    def set_render_backend(self, mode: str) -> bool:
        """切换实时看图后端（'gpu' / 'cpu'）；导出始终走 CPU 矢量渲染。"""
        ok = self.plot.set_backend(mode)
        self._sync_render_badge()
        return ok

    def _build_expression_card(self):
        f, lay = card(16, 8)
        f.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        top = QHBoxLayout()
        top.setSpacing(8)
        title = label("函数表达式", 13.5, 700, T.INK)
        title.setStyleSheet(f"color:{T.INK}; background:transparent;")
        top.addWidget(title)
        helper = label("直接修改后自动更新 · 最多同时绘制 4 条曲线", 8.7, 400, T.MUTED)
        helper.setStyleSheet(f"color:{T.MUTED}; background:transparent;")
        top.addWidget(helper)
        top.addStretch(1)
        lay.addLayout(top)
        for i in range(SLOT_COUNT):
            edit = QLineEdit()
            edit.setPlaceholderText("输入关于 x 的表达式，例如 a*sin(b*x + c) + d" if i == 0 else "输入关于 x 的表达式，留空则不绘制")
            edit.setMinimumHeight(42)
            edit.setClearButtonEnabled(False)
            edit.setAccessibleName(f"函数 {SLOT_NAMES[i]} 的表达式")
            edit.installEventFilter(self)
            self._edit_widgets[i] = edit
            edit.textChanged.connect(lambda text, slot=i: self._on_expr_text(slot, text))
            edit.returnPressed.connect(self._commit_edits)
            row_w = QWidget()
            row_l = QVBoxLayout(row_w)
            row_l.setContentsMargins(0, 0, 0, 0)
            row_l.setSpacing(3)
            row = QHBoxLayout()
            row.setSpacing(7)
            dot = QPushButton("●")
            dot.setFixedSize(31, 38)
            dot.setCursor(Qt.CursorShape.PointingHandCursor)
            dot.setToolTip("设为当前函数（点击彩色圆点）")
            dot.setAccessibleName(f"设为当前函数 {SLOT_NAMES[i]}")
            dot.clicked.connect(lambda _=False, slot=i: self._set_active(slot))
            row.addWidget(dot)
            name = label(SLOT_NAMES[i], 11.2, 700, T.CURVE_COLORS[i], family="math")
            name.setFixedWidth(48)
            name.setStyleSheet(f"color:{T.CURVE_COLORS[i]}; background:transparent;")
            row.addWidget(name)
            row.addWidget(edit, 1)
            vis = QPushButton("隐藏")
            vis.setMinimumSize(60, 38)
            vis.setCursor(Qt.CursorShape.PointingHandCursor)
            vis.clicked.connect(lambda _=False, slot=i: self._toggle_visible(slot))
            row.addWidget(vis)
            clear = QPushButton("×")
            clear.setFixedSize(36, 38)
            clear.setToolTip("清空这一行的表达式")
            clear.setAccessibleName(f"清空 {SLOT_NAMES[i]}")
            clear.setFont(T.ui(12.5, 500))
            clear.setCursor(Qt.CursorShape.PointingHandCursor)
            clear.clicked.connect(lambda _=False, slot=i: self._clear_slot(slot))
            row.addWidget(clear)
            row_l.addLayout(row)
            err = QLabel("")
            err.setFont(T.ui(8.8, 500))
            err.setStyleSheet(f"color:{T.DANGER}; background:transparent; padding-left:75px;")
            err.setWordWrap(True)
            err.hide()
            row_l.addWidget(err)
            lay.addWidget(row_w)
            self._row_buttons[i] = {"dot": dot, "vis": vis, "clear": clear, "error": err}
        tip = label("小提示：输入 sin(x)、cos(x)、tan(x)、sqrt(x)、abs(x)、ln(x)；常量 π 可写作 pi。", 8.5, 400, T.MUTED, wrap=True)
        tip.setStyleSheet(f"color:{T.MUTED}; background:transparent;")
        lay.addWidget(tip)
        self.expr_card = f
        self.left_layout.addWidget(f)

    def _build_parameter_card(self):
        f, lay = card(18, 8)
        f.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        top = QHBoxLayout()
        top.setSpacing(8)
        title = label("参数调节", 13.5, 700, T.INK)
        title.setStyleSheet(f"color:{T.INK}; background:transparent;")
        top.addWidget(title)
        top.addStretch(1)
        self.reset_param_btn = QPushButton("恢复默认")
        self.reset_param_btn.setProperty("variant", "link")
        self.reset_param_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_param_btn.setToolTip("把 a、b、c、d 恢复为当前示例的默认值")
        self.reset_param_btn.clicked.connect(self._reset_params)
        top.addWidget(self.reset_param_btn)
        lay.addLayout(top)
        desc = label("拖动滑块，图像与右侧观察即时更新。", 9.0, 400, T.MUTED, wrap=True)
        desc.setStyleSheet(f"color:{T.MUTED}; background:transparent;")
        lay.addWidget(desc)
        self.param_area = QVBoxLayout()
        self.param_area.setSpacing(6)
        lay.addLayout(self.param_area)
        self.no_param_label = label("当前表达式不含可调参数 a、b、c、d，可直接修改表达式加入它们。", 9.3, 400, T.MUTED, wrap=True)
        self.no_param_label.setStyleSheet(f"color:{T.MUTED}; background:transparent; padding:8px 0;")
        self.no_param_label.setVisible(False)
        lay.addWidget(self.no_param_label)
        self.param_hint = label(DEFAULT_HINT, 8.9, 400, T.MUTED, wrap=True)
        self.param_hint.setStyleSheet(f"color:{T.MUTED}; background:transparent; border-top:1px solid {T.BORDER}; padding-top:7px;")
        lay.addWidget(self.param_hint)
        self.param_card = f
        self.right_layout.addWidget(f)

    def _build_analysis_card(self):
        f, lay = card(18, 7)
        f.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        top = QHBoxLayout()
        title = label("图像观察", 13.5, 700, T.INK)
        title.setStyleSheet(f"color:{T.INK}; background:transparent;")
        top.addWidget(title)
        top.addStretch(1)
        self.analysis_pill = pill("当前 f₁(x)", T.ACCENT_SOFT, T.ACCENT_PRESS, 8.6)
        top.addWidget(self.analysis_pill)
        lay.addLayout(top)
        sub = label("基于数值采样的近似结论，随参数与视野变化。", 8.8, 400, T.MUTED, wrap=True)
        sub.setStyleSheet(f"color:{T.MUTED}; background:transparent;")
        lay.addWidget(sub)
        self.analysis_area = QVBoxLayout()
        self.analysis_area.setSpacing(4)
        lay.addLayout(self.analysis_area)
        note = label("观察窗口与数值精度会影响结果，请以解析推理为准。", 8.5, 400, T.MUTED, wrap=True)
        note.setStyleSheet(f"color:{T.MUTED}; background:transparent;")
        lay.addWidget(note)
        self.analysis_card = f
        self.right_layout.addWidget(f)

    # ======================= 状态与交互 =======================
    def _blank_state(self) -> dict:
        return {"exprs": [""] * SLOT_COUNT, "visible": [False] * SLOT_COUNT,
                "params": dict(self.params), "param_defaults": dict(self.param_defaults),
                "active": self.active, "view": dict(self.view),
                "default_view": dict(self.home_view), "source_preset": self.source_preset,
                "source_title": self.source_title}

    def export_workspace(self) -> dict:
        return {"kind": "lab", "title": self.source_title or "自定义函数实验",
                "exprs": [s["expr"] for s in self.slots], "visible": [bool(s["visible"]) for s in self.slots],
                "params": {k: float(v) for k, v in self.params.items()},
                "param_defaults": {k: float(v) for k, v in self.param_defaults.items()},
                "active": int(self.active), "view": dict(self.view),
                "default_view": dict(self.home_view), "source_preset": self.source_preset,
                "source_title": self.source_title}

    def load_workspace(self, data: dict) -> None:
        if not isinstance(data, dict):
            return
        exprs = data.get("exprs", [""] * SLOT_COUNT)
        vis = data.get("visible", [])
        vals = data.get("params", {})
        self._loading = True
        try:
            for i in range(SLOT_COUNT):
                expr = str(exprs[i]) if isinstance(exprs, list) and i < len(exprs) else ""
                visible = bool(vis[i]) if isinstance(vis, list) and i < len(vis) else False
                self.slots[i] = {"expr": expr, "visible": visible and bool(expr.strip()), "tree": None, "error": ""}
            for name in PARAM_NAMES:
                try:
                    self.params[name] = float(vals.get(name, self.params.get(name, 0.0)))
                except (TypeError, ValueError):
                    pass
            defaults = data.get("param_defaults") or self.params
            for name in PARAM_NAMES:
                try:
                    self.param_defaults[name] = float(defaults.get(name, self.params[name]))
                except (TypeError, ValueError, AttributeError):
                    self.param_defaults[name] = self.params[name]
            try:
                self.active = max(0, min(SLOT_COUNT - 1, int(data.get("active", 0))))
            except (TypeError, ValueError):
                self.active = 0
            self.home_view = self._safe_view(data.get("default_view"), default_view())
            self.view = self._safe_view(data.get("view"), self.home_view)
            self.source_preset = data.get("source_preset") if isinstance(data.get("source_preset"), str) else None
            self.source_title = str(data.get("source_title") or "")
        finally:
            self._loading = False
        self._apply_state_to_widgets()
        self._commit_edits()
        self.plot.set_view(self.view, self.home_view)
        self._update_analysis()
        self.notify.emit("工作区已载入。")

    def _safe_view(self, view, fallback: dict) -> Dict[str, float]:
        out = dict(fallback)
        if isinstance(view, dict):
            for k in ("cx", "cy", "xhalf"):
                try:
                    if k in view and math.isfinite(float(view[k])):
                        out[k] = float(view[k])
                except (TypeError, ValueError):
                    pass
        if out.get("xhalf", 1) <= 0.05:
            out["xhalf"] = 8.5
        return out

    def _apply_state_to_widgets(self):
        self._loading = True
        try:
            for i in range(SLOT_COUNT):
                edit = self._edit_widgets[i]
                edit.blockSignals(True)
                edit.setText(self.slots[i]["expr"])
                edit.blockSignals(False)
                self._style_slot_widgets(i)
            self._rebuild_parameters(force=True)
            self._sync_param_values()
        finally:
            self._loading = False

    def load_preset(self, preset) -> None:
        if isinstance(preset, str):
            preset = PRESET_BY_ID.get(preset)
        if not isinstance(preset, dict):
            return
        exprs = list(preset.get("functions", []))[:SLOT_COUNT]
        self._loading = True
        try:
            for i in range(SLOT_COUNT):
                expr = exprs[i] if i < len(exprs) else ""
                self.slots[i] = {"expr": expr, "visible": bool(expr.strip()), "tree": None, "error": ""}
            pd = dict(preset.get("params", {}))
            for name in PARAM_NAMES:
                try:
                    self.params[name] = float(pd.get(name, {"a": 1.0, "b": 1.0, "c": 0.0, "d": 0.0}[name]))
                except (TypeError, ValueError):
                    pass
            self.param_defaults = dict(self.params)
            self.active = 0
            self.home_view = self._safe_view(preset.get("view"), default_view())
            self.view = dict(self.home_view)
            self.source_preset = preset.get("id")
            self.source_title = str(preset.get("title", ""))
        finally:
            self._loading = False
        self._apply_state_to_widgets()
        self._commit_edits()
        self.plot.set_view(self.view, self.home_view)
        self.scroll.verticalScrollBar().setValue(0)
        self._update_analysis()

    def new_experiment(self):
        self.load_preset(PRESET_BY_ID.get("sine", PRESETS[0]))
        self.notify.emit("已新建实验，可输入自己的函数。")

    def _random_preset(self):
        pool = [p for p in PRESETS if p.get("id") != self.source_preset]
        preset = random.choice(pool or PRESETS)
        self.load_preset(preset)
        self.notify.emit(f"随机示例：{preset.get('title', '')}")

    def _reset_all(self):
        if self.source_preset and self.source_preset in PRESET_BY_ID:
            preset = PRESET_BY_ID[self.source_preset]
            self.load_preset(preset)
            self.notify.emit("已重置为当前示例的初始状态。")
        else:
            self.load_preset(PRESETS[0])
            self.notify.emit("已重置为初始实验。")

    def _parse_slot(self, i: int) -> bool:
        slot = self.slots[i]
        text = slot["expr"].strip()
        if not text:
            slot.update({"tree": None, "error": ""})
            return True
        try:
            tree, _ = parse_expression(text)
            if tree is None:
                raise ExpressionError("表达式为空")
            # 试算，捕获域错误并不视为语法错误；仅做 tiny 解析确认
            slot.update({"tree": tree, "error": ""})
            return True
        except ExpressionError as exc:
            slot.update({"tree": None, "error": str(exc)})
            return False
        except Exception:
            slot.update({"tree": None, "error": "无法识别该表达式，请检查运算符、括号和函数名。"})
            return False

    def _on_expr_text(self, slot: int, text: str):
        if self._loading:
            return
        self.slots[slot]["expr"] = text
        self._edit_timer.start(240)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.FocusIn and isinstance(obj, QLineEdit):
            for i, edit in self._edit_widgets.items():
                if edit is obj and i != self.active:
                    self._set_active(i)
                    break
        return super().eventFilter(obj, event)

    def _commit_edits(self):
        self._edit_timer.stop()
        for i in range(SLOT_COUNT):
            self._parse_slot(i)
            self._style_slot_widgets(i)
        self._rebuild_parameters()
        self._refresh_plot()
        self._schedule_analysis()

    def _style_slot_widgets(self, i: int):
        slot = self.slots[i]
        edit = self._edit_widgets[i]
        has_error = bool(slot.get("error"))
        invalid = "true" if has_error else "false"
        if edit.property("invalid") != invalid:
            edit.setProperty("invalid", invalid)
            edit.style().unpolish(edit)
            edit.style().polish(edit)
            edit.update()
        btns = self._row_buttons[i]
        err = btns["error"]
        err.setText(slot.get("error") or "")
        err.setVisible(bool(slot.get("error")))
        dot = btns["dot"]
        active = i == self.active
        col = T.CURVE_COLORS[i]
        dot.setStyleSheet(
            f"QPushButton {{ color:{col}; background:{'#FFF1E9' if active else 'transparent'};"
            f" border:2px solid {col if active else 'transparent'}; border-radius:11px;"
            " padding:0px; min-height:0px; font-size:15pt; font-weight:700; }"
            f"QPushButton:hover {{ background:{col}22; }}"
        )
        vis = btns["vis"]
        visible = bool(slot.get("visible"))
        vis.setText("隐藏" if visible else "显示")
        vis.setStyleSheet(
            "QPushButton { min-height:0px; padding:5px 9px; border-radius:9px; font-size:9.2pt; font-weight:600;"
            + (f" background:{T.SURFACE_2}; color:{T.INK}; border:1px solid {T.BORDER}; }}"
               f"QPushButton:hover {{ background:{T.ACCENT_SOFT}; border-color:#F1B69D; }}")
            if visible else
            "QPushButton { min-height:0px; padding:5px 9px; border-radius:9px; font-size:9.2pt; font-weight:600;"
            f" background:{T.ACCENT_SOFT}; color:{T.ACCENT_PRESS}; border:1px solid transparent; }}"
            f"QPushButton:hover {{ background:#FAD9C8; }}"
        )
        clr = btns["clear"]
        clr.setStyleSheet(
            "QPushButton { min-height:0px; padding:0px; border-radius:9px; font-size:12pt; font-weight:500;"
            f" background:{T.SURFACE_2}; color:{T.MUTED}; border:1px solid {T.BORDER}; }}"
            f"QPushButton:hover {{ background:{T.DANGER_SOFT}; color:{T.DANGER}; border-color:#F0BEB7; }}"
        )

    def _set_active(self, i: int):
        if i == self.active or not (0 <= i < SLOT_COUNT):
            return
        self.active = i
        for k in range(SLOT_COUNT):
            self._style_slot_widgets(k)
        self.active_legend.setText("● " + SLOT_NAMES[i])
        self.active_legend.setStyleSheet(f"color:{T.CURVE_COLORS[i]}; background:transparent;")
        self.analysis_pill.setText(f"当前 {SLOT_NAMES[i]}")
        self._rebuild_parameters()
        self._sync_param_values()
        self._refresh_plot()
        self._update_analysis()

    def _toggle_visible(self, i: int):
        slot = self.slots[i]
        if not slot["expr"].strip():
            self.notify.emit("请先输入表达式，再显示这条曲线。")
            return
        slot["visible"] = not slot["visible"]
        self._style_slot_widgets(i)
        self._refresh_plot()
        self._schedule_analysis()

    def _clear_slot(self, i: int):
        self.slots[i].update({"expr": "", "visible": False, "tree": None, "error": ""})
        self._loading = True
        self._edit_widgets[i].clear()
        self._loading = False
        self._style_slot_widgets(i)
        if i == self.active:
            # 自动切换到另一条可见曲线，若没有则保留当前空槽提示
            for j in range(SLOT_COUNT):
                if j != i and self.slots[j]["visible"] and self.slots[j]["expr"].strip():
                    self.active = j
                    break
            for k in range(SLOT_COUNT):
                self._style_slot_widgets(k)
            self.active_legend.setText("● " + SLOT_NAMES[self.active])
            self.active_legend.setStyleSheet(f"color:{T.CURVE_COLORS[self.active]}; background:transparent;")
            self.analysis_pill.setText(f"当前 {SLOT_NAMES[self.active]}")
        self._rebuild_parameters(force=True)
        self._sync_param_values()
        self._refresh_plot()
        self._update_analysis()
        self.notify.emit(f"已清空 {SLOT_NAMES[i]}。")

    def _refresh_plot(self):
        fns = []
        for i, slot in enumerate(self.slots):
            fns.append({"slot": i, "name": SLOT_NAMES[i], "short": SLOT_SHORT[i],
                        "tree": slot.get("tree"), "visible": bool(slot.get("visible")),
                        "color": T.CURVE_COLORS[i]})
        self.plot.set_data(fns, dict(self.params), self.active)

    # ======================= 参数面板 =======================
    def _used_params(self) -> List[str]:
        fn = self.slots[self.active] if 0 <= self.active < SLOT_COUNT else None
        if not fn or fn.get("tree") is None:
            return []
        try:
            needed = set(function_needs(fn["tree"]))
        except Exception:
            needed = set()
        return [n for n in PARAM_NAMES if n in needed]

    def _role_map(self) -> Dict[str, str]:
        if self.source_preset in PARAM_ROLES:
            return PARAM_ROLES[self.source_preset]
        expr = self.slots[self.active].get("expr", "")
        compact = expr.replace(" ", "")
        if "sin" in compact or "cos" in compact:
            return PARAM_ROLES["sine"]
        if "tan" in compact:
            return {"a": "纵向伸缩", "b": "频率 / 横向伸缩", "c": "左右平移", "d": "上下平移"}
        if "exp" in compact or "^x" in compact:
            return {"a": "纵向伸缩", "b": "横向伸缩", "c": "左右平移", "d": "上下平移"}
        if "ln" in compact or "log" in compact:
            return {"a": "纵向伸缩（可为负）", "d": "上下平移"}
        return {}

    def _hint_for_active(self) -> str:
        if self.source_preset in PARAM_HINTS:
            return PARAM_HINTS[self.source_preset]
        used = self._used_params()
        if not used:
            return "当前表达式暂未使用参数 a、b、c、d；可把它们写进表达式，再拖动滑块观察。"
        return DEFAULT_HINT

    def _rebuild_parameters(self, force: bool = False):
        used = tuple(self._used_params())
        if not force and used == self._param_names_shown:
            self.param_hint.setText(self._hint_for_active())
            return
        self._param_names_shown = used
        for n in reversed(range(self.param_area.count())):
            item = self.param_area.takeAt(n)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self._param_widgets = {}
        self._roles = self._role_map()
        self.no_param_label.setVisible(len(used) == 0)
        for name in used:
            row = QWidget()
            lay = QVBoxLayout(row)
            lay.setContentsMargins(0, 2, 0, 2)
            lay.setSpacing(0)
            top = QHBoxLayout()
            top.setSpacing(6)
            sym = label(name, 12.0, 700, T.ACCENT_PRESS, family="math")
            sym.setStyleSheet(f"color:{T.ACCENT_PRESS}; background:transparent;")
            sym.setFixedWidth(22)
            top.addWidget(sym)
            role = label(self._roles.get(name, "参数"), 9.6, 500, T.INK)
            role.setStyleSheet(f"color:{T.INK}; background:transparent;")
            top.addWidget(role)
            top.addStretch(1)
            val = QLabel("")
            val.setFont(T.num(11.2, 600))
            val.setStyleSheet(f"color:{T.ACCENT_PRESS}; background:transparent;")
            val.setMinimumWidth(42)
            val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            top.addWidget(val)
            lay.addLayout(top)
            slider = QSlider(Qt.Orientation.Horizontal)
            low, high = PARAM_META[name]
            slider.setRange(int(round(low * 10)), int(round(high * 10)))
            slider.setSingleStep(1)
            slider.setPageStep(2)
            slider.setMinimumHeight(36)
            slider.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            slider.setAccessibleName(f"参数 {name}：{self._roles.get(name, '参数')}")
            slider.valueChanged.connect(lambda v, nm=name: self._on_slider(nm, v))
            lay.addWidget(slider)
            self.param_area.addWidget(row)
            self._param_widgets[name] = {"row": row, "role": role, "value": val, "slider": slider}
        self.param_hint.setText(self._hint_for_active())
        self._sync_param_values()
        self.param_card.adjustSize()

    def _sync_param_values(self):
        for name, ws in self._param_widgets.items():
            val = float(self.params.get(name, 0.0))
            ws["value"].setText(f"{val:.1f}".replace("-", "−"))
            low, high = PARAM_META[name]
            sval = int(round(max(low, min(high, val)) * 10))
            ws["slider"].blockSignals(True)
            ws["slider"].setValue(sval)
            ws["slider"].blockSignals(False)

    def _on_slider(self, name: str, raw: int):
        if self._loading:
            return
        value = raw / 10.0
        self.params[name] = value
        ws = self._param_widgets.get(name)
        if ws:
            ws["value"].setText(f"{value:.1f}".replace("-", "−"))
        self._refresh_plot()
        self._schedule_analysis()

    def _reset_params(self):
        self.params = {k: float(self.param_defaults.get(k, self.params.get(k, 0.0))) for k in PARAM_NAMES}
        self._sync_param_values()
        self._refresh_plot()
        self._schedule_analysis()
        self.notify.emit("参数已恢复为默认值。")

    # ======================= 数值分析 =======================
    def _schedule_analysis(self):
        self._analysis_timer.start(75)

    def _clear_layout(self, lay):
        while lay.count():
            item = lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
            elif item.layout() is not None:
                self._clear_layout(item.layout())

    def _analysis_row(self, head: str, value: str, head_width: int = 60) -> QWidget:
        w = QWidget()
        row = QHBoxLayout(w)
        row.setContentsMargins(0, 1, 0, 1)
        row.setSpacing(8)
        h = label(head, 9.2, 500, T.MUTED)
        h.setStyleSheet(f"color:{T.MUTED}; background:transparent;")
        h.setFixedWidth(head_width)
        h.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        row.addWidget(h, alignment=Qt.AlignmentFlag.AlignTop)
        v = label(value, 9.3, 500, T.INK, wrap=True)
        v.setStyleSheet(f"color:{T.INK}; background:transparent;")
        v.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        row.addWidget(v, 1)
        return w

    def _update_analysis(self):
        self._analysis_timer.stop()
        self._clear_layout(self.analysis_area)
        i = self.active
        fn = self.slots[i] if 0 <= i < SLOT_COUNT else None
        if fn is None or fn.get("tree") is None or not fn.get("visible"):
            msg = "这条曲线当前未显示。点击「显示」或输入一个有效表达式，再观察它的零点与极值。"
            if fn is None or not str(fn.get("expr", "")).strip():
                msg = "当前还没有函数。请在左侧输入一个关于 x 的表达式，例如 a*sin(b*x + c) + d。"
            elif fn.get("error"):
                msg = "表达式暂时无法解析，修正左侧标红的输入后，这里会自动更新图像观察。"
            lbl = label(msg, 9.5, 400, T.MUTED, wrap=True)
            lbl.setStyleSheet(f"color:{T.MUTED}; background:transparent; padding:8px 0;")
            self.analysis_area.addWidget(lbl)
            return
        try:
            xmin = self.view["cx"] - self.view["xhalf"]
            xmax = self.view["cx"] + self.view["xhalf"]
            an = analyze_function(fn["tree"], self.params, xmin, xmax, 560)
        except Exception as exc:
            lbl = label(f"暂时无法完成数值分析：{exc}", 9.3, 400, T.MUTED, wrap=True)
            self.analysis_area.addWidget(lbl)
            return
        # 零点
        if an.zeros:
            zeros = an.zeros[:6]
            text = ", ".join(f"x ≈ {_fmt(z, 2)}" for z in zeros)
            if len(an.zeros) > 6:
                text += f"    … 共 {len(an.zeros)} 个"
            self.analysis_area.addWidget(self._analysis_row("零点", text))
        else:
            self.analysis_area.addWidget(self._analysis_row("零点", "当前窗口内未找到零点"))
        # y 截距
        if an.y_intercept is None:
            self.analysis_area.addWidget(self._analysis_row("y 轴交点", "在 x = 0 处无定义"))
        else:
            self.analysis_area.addWidget(self._analysis_row("y 轴交点", f"(0, {_fmt(an.y_intercept, 2)})"))
        # 极值
        if an.extrema:
            ext = an.extrema[:6]
            text = "\n".join(
                f"{e['kind']}  ({_fmt(e['x'], 2)}, {_fmt(e['y'], 2)})" for e in ext
            )
            if len(an.extrema) > 6:
                text += f"\n… 共发现 {len(an.extrema)} 个极值点"
            self.analysis_area.addWidget(self._analysis_row("局部极值", text, 60))
        else:
            self.analysis_area.addWidget(self._analysis_row("局部极值", "当前窗口内未检测到局部极值点"))
        self.analysis_area.addWidget(self._analysis_row("奇偶性", f"{an.parity}\n{an.parity_note}" if getattr(an, "parity_note", "") else an.parity))

    def on_show(self):
        self._edit_timer.stop()

    # ======================= 单独看图 =======================
    @property
    def focus_mode(self) -> bool:
        """当前是否处于同窗的“单独看图”模式。"""
        return self._focus_mode

    def enter_focus(self):
        """隐藏编辑面板，只留下当前图像；仍在本窗口、本图的数据与视野中。"""
        if self._focus_mode:
            return
        self._commit_edits()
        self._update_analysis()
        self._focus_mode = True
        self.header_widget.hide()
        self.expr_card.hide()
        self.right.hide()
        self.focus_exit_btn.show()
        self._focus_shortcut.setEnabled(True)
        self.root.setContentsMargins(20, 16, 20, 16)
        self.root.setSpacing(0)
        self.plot_card.updateGeometry()
        self.body.updateGeometry()
        self.plot.setFocus(Qt.FocusReason.OtherFocusReason)
        self.focusChanged.emit(True)

    def exit_focus(self, *_args):
        """退出单独看图，原样恢复表达式、参数与分析面板。"""
        if not self._focus_mode:
            return
        self._focus_mode = False
        self._focus_shortcut.setEnabled(False)
        self.focus_exit_btn.hide()
        self.header_widget.show()
        self.expr_card.show()
        self.right.show()
        # 重新套用常规页边距、标题字号和按钮高度。
        self._compact = None
        self._sync_layout(self.width())
        self.root.invalidate()
        self.content.updateGeometry()
        self.body.updateGeometry()
        self.focusChanged.emit(False)
        self.focus_btn.setFocus(Qt.FocusReason.OtherFocusReason)

    def keyPressEvent(self, event):
        # 除窗口级 Esc 快捷键外，也支持从画布/退出按钮冒泡的按键事件，
        # 这样即使焦点在子控件上，退出看图也始终可用。
        if self._focus_mode and event.key() == Qt.Key.Key_Escape:
            self.exit_focus()
            event.accept()
            return
        super().keyPressEvent(event)

    # ======================= 响应式 =======================
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._sync_layout(event.size().width())

    def _sync_layout(self, width: int):
        stacked = width < 960
        if stacked != self._stacked:
            self._stacked = stacked
            self.body_layout.setDirection(QBoxLayout.Direction.TopToBottom if stacked else QBoxLayout.Direction.LeftToRight)
            self.body_layout.setSpacing(14 if stacked else 16)
            if stacked:
                self.right.setMinimumWidth(0)
                self.right.setMaximumWidth(16777215)
                self.right.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
                self.body_layout.setStretchFactor(self.right, 0)
            else:
                self.right.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Maximum)
                self.right.setFixedWidth(360 if width >= 1120 else 334)
                self.body_layout.setStretchFactor(self.right, 0)
        compact = width < 960
        if compact != self._compact:
            self._compact = compact
            m = 22 if compact else 28
            self.root.setContentsMargins(m, 18 if compact else 22, m, 22)
            self.root.setSpacing(12)
            # 窄窗口把页眉按钮间距收紧一点，保证“单独看图”等操作都完整可见。
            self.header_layout.setSpacing(4 if compact else 8)
            self.title_label.setFont(T.ui(22 if compact else 25.5, 700))
            self.subtitle.setFont(T.ui(9.2 if compact else 9.7, 400))
            # 真正窄屏时优先保证五个操作按钮完整可点；标题仍然清晰。
            self.subtitle.setVisible(not compact)
            for b in (self.lib_btn, self.random_btn, self.export_btn, self.reset_btn, self.focus_btn):
                b.setMinimumHeight(38 if compact else 40)
            self.plot.setMinimumHeight(340 if compact else 356)
            self.lib_btn.setText("图库示例" if not compact else "图库示例")

    # ======================= 导出 =======================
    def _export_default_path(self, ext: str) -> str:
        safe = "".join(ch for ch in (self.source_title or "函数图像") if ch not in '\\/:*?"<>|').strip() or "函数图像"
        folder = Path.home() / "Pictures"
        if not folder.exists():
            folder = Path.home()
        return str(folder / f"67函数-{safe}.{ext}")

    def _export_image_dialog(self):
        path, chosen = QFileDialog.getSaveFileName(
            self, "导出函数图像", self._export_default_path("png"),
            "PNG 高清图像 (*.png);;SVG 矢量图 (*.svg)",
        )
        if not path:
            return
        if not Path(path).suffix:
            path += ".svg" if "SVG" in chosen else ".png"
        self.export_to(path)

    def export_to(self, path: str) -> bool:
        path = str(path)
        try:
            if path.lower().endswith(".svg"):
                gen = QSvgGenerator()
                gen.setFileName(path)
                gen.setSize(QSize(1600, 1000))
                gen.setViewBox(QRectF(0, 0, 1600, 1000))
                gen.setTitle("67函数 · 函数图像")
                gen.setDescription("67函数 Aurora — 由 Qt QPainter 导出的矢量函数图像")
                p = QPainter(gen)
                try:
                    self.plot.paint_contents(p, QRectF(0, 0, 1600, 1000), interactive=False, radius=0.0)
                finally:
                    p.end()
            else:
                img = self.plot.render_image(1600, 1000)
                if not img.save(path, "PNG"):
                    raise OSError("无法写入 PNG 文件")
            self.notify.emit(f"图像已导出：{Path(path).name}")
            return True
        except Exception as exc:
            self.notify.emit(f"导出失败：{exc}", )
            return False
