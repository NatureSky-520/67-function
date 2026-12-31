"""教师教案页：学习目标、探究问题、板书小结与可隐藏的教师参考。"""
from __future__ import annotations

from typing import Dict, Optional, Union

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QApplication, QBoxLayout, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)

from . import qt_theme as T
from .curriculum import PRESET_BY_ID, PRESETS
from .qt_library import CAT_STYLE, formula_text
from .qt_lesson_data import LESSON_PLANS
from .qt_theme import AdaptiveRow, button, card, hline, label, pill


def _tint_box(bg: str, title: str, body: str, accent: str) -> QFrame:
    f = QFrame()
    f.setStyleSheet(f"QFrame {{ background:{bg}; border:none; border-radius:12px; }}")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(14, 12, 14, 12)
    lay.setSpacing(5)
    title_label = label(title, 9.5, 700, accent)
    title_label.setStyleSheet(f"color:{accent}; background:transparent;")
    lay.addWidget(title_label)
    body_label = label(body, 9.5, 400, T.INK_2, wrap=True)
    body_label.setStyleSheet(f"color:{T.INK_2}; background:transparent;")
    lay.addWidget(body_label)
    return f


def _section_title(n: str, title: str, hint: str) -> QHBoxLayout:
    row = QHBoxLayout()
    row.setSpacing(10)
    nlabel = label(n, 9.5, 700, T.ACCENT_PRESS, family="num")
    nlabel.setStyleSheet(f"color:{T.ACCENT_PRESS}; background:{T.ACCENT_SOFT}; border-radius:6px; padding:3px 6px;")
    row.addWidget(nlabel, alignment=Qt.AlignmentFlag.AlignTop)
    t = label(title, 13.5, 700, T.INK)
    row.addWidget(t, alignment=Qt.AlignmentFlag.AlignTop)
    h = label(hint, 9.2, 400, T.MUTED, wrap=True)
    h.setStyleSheet(f"color:{T.MUTED};")
    row.addWidget(h, 1, alignment=Qt.AlignmentFlag.AlignTop)
    return row


class LessonView(QWidget):
    back = Signal()
    openLab = Signal(str)
    notify = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("lessonView")
        self.preset: Optional[dict] = None
        self._hint_visible = True
        self._stacked = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(self.scroll)
        self.content = QWidget()
        self.root = QVBoxLayout(self.content)
        self.root.setContentsMargins(32, 24, 32, 26)
        self.root.setSpacing(12)
        self.scroll.setWidget(self.content)

        top = QHBoxLayout()
        top.setSpacing(8)
        self.back_btn = button("← 返回图库", "secondary", 38, 98)
        self.copy_btn = button("复制教案", "soft", 38, 92)
        self.open_btn = button("在实验室打开", "dark", 38, 116)
        self.back_btn.clicked.connect(self.back)
        self.copy_btn.clicked.connect(self._copy_plan)
        self.open_btn.clicked.connect(self._open_lab)
        top.addWidget(self.back_btn)
        top.addStretch(1)
        top.addWidget(self.copy_btn)
        top.addWidget(self.open_btn)
        self.root.addLayout(top)

        self.title_label = label("", 25.5, 700, T.INK)
        self.title_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.root.addWidget(self.title_label)
        self.subtitle_label = label("", 9.6, 500, T.MUTED, wrap=True)
        self.subtitle_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.root.addWidget(self.subtitle_label)
        self.root.addSpacing(2)

        self.body = QWidget()
        self.body_layout = QHBoxLayout(self.body)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(18)
        self.root.addWidget(self.body)

        # ---------- 左栏 ----------
        self.left = QWidget()
        self.left.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        self.left_layout = QVBoxLayout(self.left)
        self.left_layout.setContentsMargins(0, 0, 0, 0)
        self.left_layout.setSpacing(14)
        self.objectives_card, obj_lay = card(20, 10)
        self.objectives_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        obj_lay.addLayout(_section_title("01", "学习目标", "学生学完这节课，能够……"))
        self.obj_box = QVBoxLayout()
        self.obj_box.setSpacing(8)
        obj_lay.addLayout(self.obj_box)
        obj_lay.addWidget(hline())
        self.key_row = AdaptiveRow(threshold=560, spacing=10)
        self.key_box = _tint_box(T.TEAL_SOFT, "教学重点", "", T.TEAL)
        self.diff_box = _tint_box(T.ACCENT_SOFT, "教学难点", "", "#A4421E")
        self.key_row.add_widget(self.key_box, 1)
        self.key_row.add_widget(self.diff_box, 1)
        obj_lay.addWidget(self.key_row)
        self.left_layout.addWidget(self.objectives_card)

        self.inquiry_card, inq_lay = card(20, 10)
        self.inquiry_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        inq_lay.addLayout(_section_title("02", "探究活动", "用问题串驱动观察、猜想与说理。"))
        self.q_box = QVBoxLayout()
        self.q_box.setSpacing(8)
        inq_lay.addLayout(self.q_box)
        advice = QFrame()
        advice.setStyleSheet(f"QFrame {{ background:{T.SURFACE_2}; border:none; border-radius:10px; }}")
        al = QVBoxLayout(advice)
        al.setContentsMargins(13, 10, 13, 11)
        al.setSpacing(4)
        ad_title = label("实施建议", 8.8, 700, "#B65A2E")
        ad_title.setStyleSheet("color:#B65A2E;background:transparent;")
        al.addWidget(ad_title)
        self.advice_text = label("先让学生独立观察图像并猜想，再拖动参数验证；鼓励用“因为……所以……”表达理由，把观察、猜想与说理连成一条线。", 9.4, 400, T.INK_2, wrap=True)
        self.advice_text.setStyleSheet(f"color:{T.INK_2};background:transparent;")
        al.addWidget(self.advice_text)
        inq_lay.addWidget(advice)
        self.left_layout.addWidget(self.inquiry_card)

        self.summary_card, sum_lay = card(20, 9)
        self.summary_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        sum_lay.addLayout(_section_title("03", "板书小结", "用一句话把图像与代数特征连起来。"))
        self.summary_box = QFrame()
        self.summary_box.setStyleSheet(f"QFrame {{ background:{T.NAVY}; border:none; border-radius:10px; }}")
        sl = QVBoxLayout(self.summary_box)
        sl.setContentsMargins(15, 12, 15, 12)
        self.summary_label = label("", 10.6, 500, "#FFFFFF", wrap=True, selectable=True)
        self.summary_label.setStyleSheet("color:#F7FAFD; background:transparent; line-height:145%;")
        sl.addWidget(self.summary_label)
        sum_lay.addWidget(self.summary_box)
        self.left_layout.addWidget(self.summary_card)
        self.left_layout.addStretch(1)
        self.body_layout.addWidget(self.left, 1)

        # ---------- 右栏 ----------
        self.right = QWidget()
        self.right.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self.right_layout = QVBoxLayout(self.right)
        self.right_layout.setContentsMargins(0, 0, 0, 0)
        self.right_layout.setSpacing(14)

        self.hero = QFrame()
        self.hero.setStyleSheet(f"QFrame {{ background:{T.NAVY}; border:none; border-radius:16px; }}")
        hl = QVBoxLayout(self.hero)
        hl.setContentsMargins(21, 19, 21, 19)
        hl.setSpacing(7)
        card_top = label("FUNCTION CARD  /  函数速览", 8.4, 700, "#FFB797")
        card_top.setStyleSheet("color:#FFB797; background:transparent;")
        hl.addWidget(card_top)
        self.hero_title = label("", 16.5, 700, "#FFFFFF")
        self.hero_title.setStyleSheet("color:#FFFFFF; background:transparent;")
        hl.addWidget(self.hero_title)
        self.hero_formula = label("", 17.5, 500, "#FFFFFF", family="math", wrap=True)
        self.hero_formula.setStyleSheet("color:#F6FAFF; background:transparent; padding-top:3px;")
        hl.addWidget(self.hero_formula)
        hl.addSpacing(2)
        line = QFrame()
        line.setStyleSheet("background:#36506A; border:none; max-height:1px;")
        line.setFixedHeight(1)
        hl.addWidget(line)
        hero_kw = label("观察关键词", 8.3, 500, "#A4B8CD")
        hero_kw.setStyleSheet("color:#A4B8CD; background:transparent;")
        hl.addWidget(hero_kw)
        self.hero_tag = label("", 10.2, 500, "#FFFFFF", wrap=True)
        self.hero_tag.setStyleSheet("color:#FFFFFF; background:transparent;")
        hl.addWidget(self.hero_tag)
        self.right_layout.addWidget(self.hero)

        self.intro_card, intro_lay = card(20, 9)
        self.intro_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        ih = QHBoxLayout()
        ih.addWidget(label("情境导入", 13.0, 700))
        ih.addWidget(label("从熟悉的情境或旧知识出发。", 9.0, 400, T.MUTED))
        ih.addStretch(1)
        intro_lay.addLayout(ih)
        self.intro_text = label("", 9.5, 400, T.INK_2, wrap=True)
        intro_lay.addWidget(self.intro_text)
        self.question_box = QFrame()
        self.question_box.setStyleSheet(f"QFrame {{ background:{T.SURFACE_2}; border:none; border-radius:10px; }}")
        ql = QVBoxLayout(self.question_box)
        ql.setContentsMargins(13, 10, 13, 11)
        ql.setSpacing(4)
        qtag = label("课堂开场提问", 8.7, 700, "#9A592D")
        qtag.setStyleSheet("color:#9A592D;background:transparent;")
        ql.addWidget(qtag)
        self.intro_question = label("", 9.5, 400, T.INK_2, wrap=True)
        self.intro_question.setStyleSheet(f"color:{T.INK_2};background:transparent;")
        ql.addWidget(self.intro_question)
        intro_lay.addWidget(self.question_box)
        self.right_layout.addWidget(self.intro_card)

        self.hint_card = QFrame()
        self.hint_card.setObjectName("hintCard")
        self.hint_card.setStyleSheet(
            f"QFrame#hintCard {{ background:{T.ACCENT_SOFT_2}; border:1px solid #F4CEB9; border-radius:16px; }}"
        )
        self.hint_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        hcl = QVBoxLayout(self.hint_card)
        hcl.setContentsMargins(20, 16, 20, 17)
        hcl.setSpacing(8)
        hh = QHBoxLayout()
        hint_title = label("教师参考 · 点拨提示", 12.5, 700, T.ACCENT_PRESS)
        hint_title.setStyleSheet(f"color:{T.ACCENT_PRESS}; background:transparent;")
        hh.addWidget(hint_title)
        hh.addStretch(1)
        self.hint_btn = QPushButton("隐藏提示")
        self.hint_btn.setProperty("variant", "secondary")
        self.hint_btn.setMinimumHeight(34)
        self.hint_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.hint_btn.setFont(T.ui(9.0, 600))
        self.hint_btn.clicked.connect(self._toggle_hint)
        hh.addWidget(self.hint_btn)
        hcl.addLayout(hh)
        self.hint_text = label("", 9.7, 400, T.INK, wrap=True, selectable=True)
        hcl.addWidget(self.hint_text)
        self.hint_note = label("提示含结论与答案，投影时可先隐藏，待学生充分表达后再出示。", 8.6, 400, "#A36A46", wrap=True)
        hcl.addWidget(self.hint_note)
        self.right_layout.addWidget(self.hint_card)
        self.right_layout.addStretch(1)
        self.body_layout.addWidget(self.right, 0)
        self.root.addStretch(1)
        self.load_preset(PRESETS[5])

    def _set_tint_text(self, box: QFrame, text: str):
        labels = [w for w in box.findChildren(QLabel)]
        if len(labels) >= 2:
            labels[1].setText(text)

    def load_preset(self, preset: Union[str, Dict]):
        if isinstance(preset, str):
            preset = PRESET_BY_ID.get(preset, PRESETS[0])
        if not isinstance(preset, dict):
            return
        self.preset = preset
        plan = LESSON_PLANS.get(str(preset.get("id", "")), {})
        self.title_label.setText(f"{preset.get('title', '')} · 教师教案")
        cat = preset.get("category", "")
        self.subtitle_label.setText(
            f"课型建议：新授课 · 探究式学习    ｜    关键词：{preset.get('tag', '')}"
        )
        # 重新着色分类标签
        # （为了简洁，标题下方的主色采用分类色）
        self.subtitle_label.setStyleSheet(f"color:{T.MUTED};")
        self.hero_title.setText(preset.get("title", ""))
        self.hero_formula.setText(formula_text(preset))
        self.hero_tag.setText(preset.get("tag", ""))
        self.hero.setStyleSheet(
            f"QFrame {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #102036, stop:1 #183B55); border:none; border-radius:16px; }}"
        )
        for n in reversed(range(self.obj_box.count())):
            item = self.obj_box.takeAt(n)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        for i, obj in enumerate(plan.get("objectives", []), 1):
            row = QHBoxLayout()
            row.setSpacing(10)
            badge = QLabel(str(i))
            badge.setFixedSize(24, 24)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setFont(T.num(9.3, 700))
            badge.setStyleSheet(f"background:{T.ACCENT_SOFT}; color:{T.ACCENT_PRESS}; border-radius:6px;")
            row.addWidget(badge, alignment=Qt.AlignmentFlag.AlignTop)
            txt = label(obj, 10.4, 450 if False else 500, T.INK, wrap=True)
            txt.setStyleSheet(f"color:{T.INK};")
            row.addWidget(txt, 1)
            self.obj_box.addLayout(row)
        self._set_tint_text(self.key_box, plan.get("key", ""))
        self._set_tint_text(self.diff_box, plan.get("difficult", ""))
        for n in reversed(range(self.q_box.count())):
            item = self.q_box.takeAt(n)
            w = item.widget()
            if w is not None:
                w.deleteLater()
            elif item.layout() is not None:
                sub = item.layout()
                while sub.count():
                    k = sub.takeAt(0)
                    if k.widget() is not None:
                        k.widget().deleteLater()
        questions = list(preset.get("questions", []))[:3]
        fillers = ["先观察图像的整体形状，再聚焦一个特征，你会怎样描述它？", "只改变一个参数，图像怎样变化？把猜想和同伴说一说。", "你能举出一个反例或特殊情况，检验自己的结论吗？"]
        while len(questions) < 3:
            questions.append(fillers[len(questions)])
        for i, q in enumerate(questions[:3], 1):
            row = QHBoxLayout()
            row.setSpacing(10)
            badge = QLabel(f"{i:02d}")
            badge.setFixedSize(27, 27)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setFont(T.num(8.6, 700))
            badge.setStyleSheet(f"background:{T.NAVY}; color:white; border-radius:13px;")
            row.addWidget(badge, alignment=Qt.AlignmentFlag.AlignTop)
            txt = label(q, 10.1, 500, T.INK, wrap=True)
            row.addWidget(txt, 1)
            w = QWidget()
            w.setLayout(row)
            row.setContentsMargins(0, 0, 0, 0)
            self.q_box.addWidget(w)
        self.summary_label.setText(plan.get("summary", ""))
        self.intro_text.setText(preset.get("intro", ""))
        qs = preset.get("questions", [])
        self.intro_question.setText(qs[0] if qs else "观察屏幕上的图像，你能发现哪些规律？")
        self.hint_text.setText(preset.get("hint", ""))
        self._hint_visible = True
        self._apply_hint()
        self.scroll.verticalScrollBar().setValue(0)

    def _apply_hint(self):
        self.hint_text.setVisible(self._hint_visible)
        self.hint_note.setVisible(self._hint_visible)
        self.hint_btn.setText("隐藏提示" if self._hint_visible else "显示提示")
        if self._hint_visible:
            self.hint_card.setStyleSheet(f"QFrame#hintCard {{ background:{T.ACCENT_SOFT_2}; border:1px solid #F4CEB9; border-radius:16px; }}")
        else:
            self.hint_card.setStyleSheet(f"QFrame#hintCard {{ background:{T.SURFACE_2}; border:1px solid {T.BORDER}; border-radius:16px; }}")
        self.hint_card.adjustSize()

    def _toggle_hint(self):
        self._hint_visible = not self._hint_visible
        self._apply_hint()

    def _copy_plan(self):
        if not self.preset:
            return
        plan = LESSON_PLANS.get(str(self.preset.get("id", "")), {})
        lines = [f"{self.title_label.text()}", f"{self.subtitle_label.text()}", "", "一、学习目标"]
        lines += [f"{i}. {o}" for i, o in enumerate(plan.get("objectives", []), 1)]
        lines += ["", f"教学重点：{plan.get('key', '')}", f"教学难点：{plan.get('difficult', '')}",
                  "", "二、探究活动"]
        lines += [f"{i}. {q}" for i, q in enumerate(self.preset.get("questions", []), 1)]
        lines += ["", "实施建议：" + self.advice_text.text(), "", "三、板书小结", plan.get("summary", ""),
                  "", "四、教师参考 · 点拨提示", self.preset.get("hint", ""), "", "—— 67函数 · 教师函数教学台"]
        QApplication.clipboard().setText("\n".join(lines))
        self.notify.emit("教案已复制，可粘贴到备课文档中。")

    def _open_lab(self):
        if self.preset:
            self.openLab.emit(str(self.preset.get("id", "")))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._sync_columns(event.size().width())

    def _sync_columns(self, width: int):
        stacked = width < 900
        if stacked == self._stacked:
            return
        self._stacked = stacked
        self.body_layout.setDirection(QBoxLayout.Direction.TopToBottom if stacked else QBoxLayout.Direction.LeftToRight)
        self.body_layout.setSpacing(14 if stacked else 18)
        if stacked:
            self.right.setMinimumWidth(0)
            self.right.setMaximumWidth(16777215)
            self.right.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
            self.body_layout.setStretchFactor(self.right, 0)
            for b in self.key_row._widgets:
                pass
        else:
            self.right.setFixedWidth(345 if width >= 1040 else 320)
            self.right.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Maximum)
            self.body_layout.setStretchFactor(self.right, 0)
        compact = width < 960
        m = 22 if compact else 32
        self.root.setContentsMargins(m, 18 if compact else 24, m, 24)
        self.title_label.setFont(T.ui(22 if compact else 25.5, 700))
        self.hero_formula.setFont(T.math(15.5 if compact else 17.5, 500))

    def on_show(self):
        self.scroll.verticalScrollBar().setValue(0)
