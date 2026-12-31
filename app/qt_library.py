"""示例图库：12 个可搜索、可筛选的教学场景。"""
from __future__ import annotations

from typing import List

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)

from . import qt_theme as T
from .curriculum import CATEGORIES, PRESETS
from .qt_theme import ResponsiveGrid, button, card, label, pill


CAT_STYLE = {
    "一次与二次": (T.ACCENT_SOFT, "#B34821"),
    "幂与反比例": (T.BLUE_SOFT, "#1D5D96"),
    "三角函数": (T.TEAL_SOFT, "#0E7167"),
    "指对与综合": (T.PURPLE_SOFT, "#5B45A4"),
}


def formula_text(preset: dict) -> str:
    funcs = preset.get("functions", [])
    if len(funcs) == 1:
        return "y = " + funcs[0]
    subs = "₁₂₃₄"
    return "      ".join(f"y{subs[i]} = {f}" for i, f in enumerate(funcs[:4]))


class SceneCard(QFrame):
    def __init__(self, preset: dict, index: int, parent=None):
        super().__init__(parent)
        self.preset = preset
        self.setObjectName("card")
        self.setMinimumHeight(275)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(19, 16, 19, 17)
        lay.setSpacing(8)
        top = QHBoxLayout()
        cat = preset["category"]
        bg, fg = CAT_STYLE.get(cat, (T.ACCENT_SOFT, T.ACCENT_PRESS))
        top.addWidget(pill(cat, bg, fg, 8.6))
        top.addStretch(1)
        num = label(f"No.{index + 1:02d}", 8.8, 500, T.FAINT, family="num")
        top.addWidget(num)
        lay.addLayout(top)
        lay.addWidget(label(preset["title"], 15.0, 700, T.INK, wrap=False))
        # 公式高对比底
        formula_wrap = QFrame()
        formula_wrap.setStyleSheet(f"QFrame {{ background:{T.SURFACE_2}; border:none; border-radius:10px; }}")
        fl = QHBoxLayout(formula_wrap)
        fl.setContentsMargins(13, 9, 12, 9)
        fl.setSpacing(0)
        formula = QLabel(formula_text(preset))
        formula.setFont(T.math(13.5, 500))
        formula.setStyleSheet(f"color:{T.INK}; background:transparent;")
        formula.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        fl.addWidget(formula)
        fl.addStretch(1)
        lay.addWidget(formula_wrap)
        intro = label(preset.get("intro", ""), 9.3, 400, T.MUTED, wrap=True)
        intro.setStyleSheet(f"color:{T.MUTED}; line-height:145%;")
        lay.addWidget(intro)
        lay.addStretch(1)
        row = QHBoxLayout()
        row.setSpacing(8)
        b1 = button("在实验室打开", "primary", 38, 112)
        b2 = button("查看教案", "secondary", 38, 84)
        b1.clicked.connect(lambda: self.window().library_open_lab(self.preset["id"]) if hasattr(self.window(), "library_open_lab") else None)
        b2.clicked.connect(lambda: self.window().library_open_lesson(self.preset["id"]) if hasattr(self.window(), "library_open_lesson") else None)
        self.btn_lab, self.btn_lesson = b1, b2
        row.addWidget(b1)
        row.addWidget(b2)
        row.addStretch(1)
        lay.addLayout(row)


class LibraryView(QWidget):
    openLab = Signal(str)
    openLesson = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("libraryView")
        self.category = "全部"
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(self.scroll)
        self.content = QWidget()
        self.root = QVBoxLayout(self.content)
        self.root.setContentsMargins(32, 24, 32, 22)
        self.root.setSpacing(14)
        self.scroll.setWidget(self.content)

        head = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(3)
        titles.addWidget(label("示例图库", 27, 700, T.INK))
        titles.addWidget(label("12 个精选教学场景，从一次函数到指数增长，一键带进课堂。", 9.9, 400, T.MUTED))
        head.addLayout(titles)
        head.addStretch(1)
        self.count_pill = pill("找到 12 个教学场景", T.ACCENT_SOFT_2, T.ACCENT_PRESS, 9.0)
        self.count_pill.setStyleSheet(f"background:{T.ACCENT_SOFT}; color:{T.ACCENT_PRESS}; border-radius:14px; padding:6px 13px;")
        head.addWidget(self.count_pill, alignment=Qt.AlignmentFlag.AlignVCenter)
        self.root.addLayout(head)

        # 筛选 + 搜索
        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.chip_group = QButtonGroup(self)
        self.chip_group.setExclusive(True)
        self.chips = {}
        for cat in CATEGORIES:
            n = len(PRESETS) if cat == "全部" else sum(1 for p in PRESETS if p["category"] == cat)
            text = f"{cat}  {n}" if cat == "全部" else f"{cat}  {n}"
            b = button(text, "chip", 38)
            b.setCheckable(True)
            b.setChecked(cat == "全部")
            b.setMinimumHeight(38)
            b.clicked.connect(lambda _=False, c=cat: self._select_category(c))
            self.chip_group.addButton(b)
            self.chips[cat] = b
            bar.addWidget(b)
        bar.addStretch(1)
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索场景名称、公式或关键词")
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumWidth(210)
        self.search.setMaximumWidth(280)
        self.search.setMinimumHeight(40)
        self.search.textChanged.connect(self.refresh_cards)
        bar.addWidget(self.search)
        self.filter_bar = bar
        self.root.addLayout(bar)

        self.grid = ResponsiveGrid((2, 3), threshold=930)
        self.root.addWidget(self.grid)
        self.empty = QWidget()
        el = QVBoxLayout(self.empty)
        el.setContentsMargins(0, 44, 0, 44)
        el.setAlignment(Qt.AlignmentFlag.AlignCenter)
        el.setSpacing(10)
        icon = QLabel("⌕")
        icon.setFont(T.ui(40, 400))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet(f"color:{T.BORDER_STRONG};")
        el.addWidget(icon)
        el.addWidget(label("没有找到匹配的教学场景", 14, 700, T.INK), alignment=Qt.AlignmentFlag.AlignCenter)
        el.addWidget(label("换一个关键词，或清除筛选后再看看。", 9.8, 400, T.MUTED), alignment=Qt.AlignmentFlag.AlignCenter)
        self.clear_btn = button("清除筛选", "soft", 40, 112)
        self.clear_btn.clicked.connect(self._clear_filters)
        el.addWidget(self.clear_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        self.empty.hide()
        self.root.addWidget(self.empty)
        self.root.addStretch(1)
        self._cards: List[SceneCard] = []
        self.refresh_cards()

    def link_window(self):
        """卡片按钮通过主窗口信号转发，避免了解具体窗口类型。"""
        pass

    def _select_category(self, cat: str):
        self.category = cat
        self.refresh_cards()

    def _clear_filters(self):
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self.category = "全部"
        self.chips["全部"].setChecked(True)
        self.refresh_cards()

    def _filtered(self) -> List[dict]:
        q = self.search.text().strip().lower()
        out = []
        for p in PRESETS:
            if self.category != "全部" and p["category"] != self.category:
                continue
            hay = " ".join([p.get("title", ""), p.get("category", ""), p.get("tag", ""), p.get("intro", ""), p.get("hint", ""), " ".join(p.get("functions", []))]).lower()
            if q and q not in hay:
                continue
            out.append(p)
        return out

    def refresh_cards(self, *_):
        for i in reversed(range(self.grid.grid.count())):
            item = self.grid.grid.takeAt(i)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self.grid._items.clear()
        self._cards.clear()
        data = self._filtered()
        self.count_pill.setText(f"找到 {len(data)} 个教学场景")
        for p in data:
            idx = PRESETS.index(p)
            c = SceneCard(p, idx)
            c.btn_lab.clicked.connect(lambda _=False, pid=p["id"]: self.openLab.emit(pid))
            c.btn_lesson.clicked.connect(lambda _=False, pid=p["id"]: self.openLesson.emit(pid))
            self.grid.add_widget(c)
            self._cards.append(c)
        self.grid._cols_now = -1
        self.grid._relayout(self.grid.width())
        self.empty.setVisible(len(data) == 0)
        self.grid.setVisible(len(data) > 0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        compact = event.size().width() < 960
        if getattr(self, "_compact", None) == compact:
            return
        self._compact = compact
        m = 22 if compact else 32
        self.root.setContentsMargins(m, 20 if compact else 24, m, 22)
        self.root.setSpacing(12 if compact else 14)
        self.search.setMaximumWidth(240 if compact else 280)
        self.search.setMinimumWidth(185 if compact else 210)
        # 窄屏：搜索框独占第二行
        if compact:
            self._maybe_stack_filter(True)
        else:
            self._maybe_stack_filter(False)

    def _maybe_stack_filter(self, stack: bool):
        # 保持筛选条为单行（在支持的最小宽度下也能完整显示）；
        # 搜索框可置于筛选条右侧并自适应。若宽度不足，使用紧凑的标签。
        if stack:
            for cat, b in self.chips.items():
                b.setText(cat if cat == "全部" else cat.replace("幂与反比例", "幂/反比例").replace("一次与二次", "一次/二次").replace("指对与综合", "指对/综合"))
        else:
            for cat, b in self.chips.items():
                n = len(PRESETS) if cat == "全部" else sum(1 for p in PRESETS if p["category"] == cat)
                b.setText(f"{cat}  {n}")
        self.filter_bar.invalidate()

