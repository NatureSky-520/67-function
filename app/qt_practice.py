"""随堂练习：按板块随机组卷、即时判题、教学解析与可打印 HTML 导出。"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QAbstractButton, QBoxLayout, QButtonGroup, QFileDialog, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

from . import qt_theme as T
from .curriculum import TOPICS, build_quiz_html, generate_quiz, make_seed
from .qt_theme import button, card, label, pill


LETTERS = "ABCDE"


class OptionCard(QAbstractButton):
    """整行可点、触屏友好的选项；自绘保证高 DPI 下圆点和文字平滑。"""
    def __init__(self, index: int, text: str, parent=None):
        super().__init__(parent)
        self.index = index
        self.letter = LETTERS[index]
        self.option_text = text
        self.state_name = "idle"
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(60)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(f"选项 {self.letter}：{text}")
        self.setMouseTracking(True)

    def set_state(self, state_name: str):
        self.state_name = state_name
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(520, 62)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        r = QRectF(self.rect()).adjusted(1.2, 1.2, -1.2, -1.2)
        st = self.state_name
        hover = self.underMouse() and self.isEnabled() and st == "idle"
        down = self.isDown() and st == "idle"
        if st == "correct":
            bg, border, text_col = QColor(T.SUCCESS_SOFT), QColor(T.SUCCESS), QColor(T.INK)
        elif st == "wrong":
            bg, border, text_col = QColor(T.DANGER_SOFT), QColor(T.DANGER), QColor(T.INK)
        elif st == "muted":
            bg, border, text_col = QColor("#F7F3EC"), QColor(T.BORDER), QColor("#92978F")
        elif down:
            bg, border, text_col = QColor("#FADCC9"), QColor(T.ACCENT), QColor(T.INK)
        elif hover:
            bg, border, text_col = QColor("#FFF2E9"), QColor("#F2A384"), QColor(T.INK)
        else:
            bg, border, text_col = QColor("#FFFDF9"), QColor(T.BORDER), QColor(T.INK)
        path = QPainterPath()
        path.addRoundedRect(r, 13, 13)
        p.fillPath(path, bg)
        pen = QPen(border, 2.0 if self.hasFocus() else 1.4)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        cy = r.center().y()
        cx = r.left() + 28
        if st == "correct":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(T.SUCCESS))
            p.drawEllipse(QPointF(cx, cy), 15, 15)
            p.setPen(QPen(QColor("#FFFFFF"), 2.3))
            p.drawLine(QPointF(cx - 5.7, cy + 0.3), QPointF(cx - 1.7, cy + 4.4))
            p.drawLine(QPointF(cx - 1.7, cy + 4.4), QPointF(cx + 6.0, cy - 4.0))
            col_letter = QColor("#FFFFFF")
        elif st == "wrong":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(T.DANGER))
            p.drawEllipse(QPointF(cx, cy), 15, 15)
            p.setPen(QPen(QColor("#FFFFFF"), 2.3))
            p.drawLine(QPointF(cx - 4.6, cy - 4.6), QPointF(cx + 4.6, cy + 4.6))
            p.drawLine(QPointF(cx + 4.6, cy - 4.6), QPointF(cx - 4.6, cy + 4.6))
            col_letter = QColor("#FFFFFF")
        else:
            soft = QColor(T.ACCENT_SOFT) if st != "muted" else QColor("#EAE5DC")
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(soft)
            p.drawEllipse(QPointF(cx, cy), 15, 15)
            col_letter = QColor(T.ACCENT_PRESS) if st != "muted" else QColor("#92978F")
        f = T.num(10.5, 700)
        p.setFont(f)
        p.setPen(col_letter)
        p.drawText(QRectF(cx - 15, cy - 15, 30, 30), Qt.AlignmentFlag.AlignCenter, self.letter)
        # 选项文字
        tail = ""
        tail_col = text_col
        if st == "correct":
            tail = "正确答案"
            tail_col = QColor(T.SUCCESS)
        elif st == "wrong":
            tail = "你的选择"
            tail_col = QColor(T.DANGER)
        tail_font = T.ui(9.0, 600)
        fm_tail = QFontMetricsF(tail_font)
        tail_w = fm_tail.horizontalAdvance(tail) + 28 if tail else 0
        p.setFont(T.ui(10.8, 500))
        fm = QFontMetricsF(p.font())
        avail = max(20.0, r.right() - (cx + 25) - tail_w - 18)
        shown = fm.elidedText(self.option_text, Qt.TextElideMode.ElideRight, avail)
        p.setPen(text_col)
        p.drawText(QRectF(cx + 24, r.top(), avail, r.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, shown)
        if tail:
            p.setFont(tail_font)
            tw = fm_tail.horizontalAdvance(tail)
            p.setPen(tail_col)
            p.drawText(QRectF(r.right() - tw - 18, r.top(), tw, r.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, tail)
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
            e.accept()
            return
        super().keyPressEvent(e)


class ProgressLine(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.value = 0.0
        self.setFixedHeight(8)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_value(self, value: float):
        self.value = max(0.0, min(1.0, value))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(self.rect())
        rad = r.height() / 2
        path = QPainterPath()
        path.addRoundedRect(r, rad, rad)
        p.fillPath(path, QColor("#EDE5D8"))
        if self.value > 0:
            w = max(r.height(), r.width() * self.value)
            fill = QPainterPath()
            fill.addRoundedRect(QRectF(r.left(), r.top(), w, r.height()), rad, rad)
            p.fillPath(fill, QColor(T.ACCENT))
        p.end()


class PracticeView(QWidget):
    notify = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("practiceView")
        self.topic_id = "quadratic"
        self.count = 5
        self.seed = 0
        self.questions: List[dict] = []
        self.answers: List[Optional[int]] = []
        self.current = 0
        self.show_key = False
        self.option_buttons: List[OptionCard] = []
        self._stacked = None
        self._compact = None
        self._build_ui()
        self._new_quiz()

    def _build_ui(self):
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
        self.root.setSpacing(14)
        self.scroll.setWidget(self.content)

        header = QHBoxLayout()
        header.setSpacing(8)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        self.title_label = label("随堂练习", 25.5, 700, T.INK)
        self.title_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        titles.addWidget(self.title_label)
        self.subtitle = label("选好板块和题量，一键生成随堂小测；作答后即时反馈，还能导出纸质试卷。", 9.7, 400, T.MUTED, wrap=True)
        self.subtitle.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        titles.addWidget(self.subtitle)
        header.addLayout(titles, 1)
        self.key_btn = button("显示答案解析", "secondary", 40, 118)
        self.export_btn = button("导出可打印试卷", "dark", 40, 132)
        self.key_btn.clicked.connect(self._toggle_key)
        self.export_btn.clicked.connect(self._export_quiz_dialog)
        header.addWidget(self.key_btn, alignment=Qt.AlignmentFlag.AlignVCenter)
        header.addWidget(self.export_btn, alignment=Qt.AlignmentFlag.AlignVCenter)
        self.root.addLayout(header)

        self.body = QWidget()
        self.body_layout = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(16)
        self.body.setLayout(self.body_layout)
        self.root.addWidget(self.body)
        # 左栏
        self.left = QWidget()
        self.left.setMinimumWidth(270)
        self.left_layout = QVBoxLayout(self.left)
        self.left_layout.setContentsMargins(0, 0, 0, 0)
        self.left_layout.setSpacing(14)
        self.body_layout.addWidget(self.left, 0)
        settings_card, sl = card(18, 9)
        settings_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        sl.addWidget(label("练习设置", 13.2, 700, T.INK))
        sl.addWidget(label("同组题目不重复，换一组即换一套新题。", 8.9, 400, T.MUTED, wrap=True))
        sl.addWidget(label("知识板块", 9.4, 700, T.INK_2))
        self.topic_group = QButtonGroup(self)
        self.topic_group.setExclusive(True)
        self.topic_buttons = {}
        grid = QGridLayout()
        grid.setHorizontalSpacing(7)
        grid.setVerticalSpacing(7)
        for i, topic in enumerate(TOPICS):
            b = button(topic["label"], "chip", 38)
            b.setCheckable(True)
            b.setFont(T.ui(9.4, 600))
            b.setMinimumHeight(40)
            b.clicked.connect(lambda _=False, tid=topic["id"]: self._select_topic(tid))
            self.topic_group.addButton(b)
            self.topic_buttons[topic["id"]] = b
            grid.addWidget(b, i // 2, i % 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        sl.addLayout(grid)
        sl.addWidget(label("题量", 9.4, 700, T.INK_2))
        count_row = QHBoxLayout()
        count_row.setSpacing(7)
        self.count_group = QButtonGroup(self)
        self.count_group.setExclusive(True)
        self.count_buttons = {}
        for n in (5, 8, 10):
            b = button(f"{n} 题", "chip", 38)
            b.setCheckable(True)
            b.setFont(T.ui(9.4, 600))
            b.setMinimumHeight(40)
            b.clicked.connect(lambda _=False, num=n: self._select_count(num))
            self.count_group.addButton(b)
            self.count_buttons[n] = b
            count_row.addWidget(b, 1)
        sl.addLayout(count_row)
        self.new_btn = button("换一组题", "primary", 46)
        self.new_btn.clicked.connect(self._new_quiz)
        sl.addWidget(self.new_btn)
        sl.addWidget(label("每次生成会使用新的随机种子，题目与选项顺序都可能变化。", 8.7, 400, T.MUTED, wrap=True))
        self.settings_card = settings_card
        self.left_layout.addWidget(settings_card)

        self.stats_card, stl = card(18, 9)
        self.stats_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        st_title_row = QHBoxLayout()
        st_title_row.addWidget(label("答题进度", 13.2, 700, T.INK))
        st_title_row.addStretch(1)
        self.status_pill = pill("进行中", T.ACCENT_SOFT, T.ACCENT_PRESS, 8.8)
        st_title_row.addWidget(self.status_pill)
        stl.addLayout(st_title_row)
        stats = QHBoxLayout()
        stats.setSpacing(10)
        self.stat_answered, self.stat_correct, self.stat_accuracy = self._make_stat("已作答", "0/5", T.INK), self._make_stat("答对", "0", T.SUCCESS), self._make_stat("正确率", "—", T.ACCENT_PRESS)
        for key, widget in (("answered", self.stat_answered), ("correct", self.stat_correct), ("accuracy", self.stat_accuracy)):
            col = QVBoxLayout()
            col.setSpacing(2)
            col.addWidget(widget["value"])
            col.addWidget(widget["caption"])
            stats.addLayout(col, 1)
        stl.addLayout(stats)
        self.stats_msg = label("", 9.0, 400, T.MUTED, wrap=True)
        self.stats_msg.setStyleSheet(f"color:{T.MUTED}; background:transparent; border-top:1px solid {T.BORDER}; padding-top:7px;")
        stl.addWidget(self.stats_msg)
        self.left_layout.addWidget(self.stats_card)
        self.left_layout.addStretch(1)
        # 右栏
        self.qcard, ql = card(24, 12)
        self.qcard.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        self.q_layout = ql
        self.body_layout.addWidget(self.qcard, 1)
        top = QHBoxLayout()
        top.setSpacing(10)
        self.topic_pill = pill("二次函数", T.ACCENT_SOFT, T.ACCENT_PRESS, 9.0)
        top.addWidget(self.topic_pill)
        self.qnumber = label("第 1 / 5 题", 11.5, 700, T.INK)
        top.addWidget(self.qnumber)
        top.addStretch(1)
        self.seed_label = label("", 8.8, 400, T.FAINT, family="num")
        top.addWidget(self.seed_label)
        ql.addLayout(top)
        self.progress = ProgressLine()
        ql.addWidget(self.progress)
        self.prompt_label = label("", 14.4, 700, T.INK, wrap=True)
        self.prompt_label.setFont(T.ui(14.4, 700))
        self.prompt_label.setStyleSheet(f"color:{T.INK}; line-height:142%; padding:4px 0 2px 0;")
        self.prompt_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        ql.addWidget(self.prompt_label)
        self.options_box = QVBoxLayout()
        self.options_box.setSpacing(9)
        ql.addLayout(self.options_box)
        self.feedback_box = QFrame()
        self.feedback_box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        self.feedback_layout = QVBoxLayout(self.feedback_box)
        self.feedback_layout.setContentsMargins(16, 12, 16, 13)
        self.feedback_layout.setSpacing(5)
        self.feedback_title = QLabel("")
        self.feedback_title.setFont(T.ui(10.0, 700))
        self.feedback_text = label("", 9.7, 400, T.INK_2, wrap=True, selectable=True)
        self.feedback_layout.addWidget(self.feedback_title)
        self.feedback_layout.addWidget(self.feedback_text)
        self.feedback_box.hide()
        ql.addWidget(self.feedback_box)
        ql.addStretch(1)
        bottom = QHBoxLayout()
        bottom.setSpacing(10)
        self.prev_btn = button("← 上一题", "secondary", 44, 94)
        self.prev_btn.clicked.connect(self._prev)
        bottom.addWidget(self.prev_btn)
        self.nav_hint = label("选择一个选项即可提交，提交后立即查看反馈。", 9.0, 400, T.MUTED)
        bottom.addWidget(self.nav_hint)
        bottom.addStretch(1)
        self.next_btn = button("下一题 →", "primary", 44, 106)
        self.next_btn.clicked.connect(self._next)
        bottom.addWidget(self.next_btn)
        ql.addLayout(bottom)
        self.root.addStretch(1)

    def _make_stat(self, caption: str, value: str, color: str) -> dict:
        val = QLabel(value)
        val.setFont(T.num(20.5, 700))
        val.setStyleSheet(f"color:{color}; background:transparent;")
        cap = label(caption, 8.8, 400, T.MUTED)
        cap.setStyleSheet(f"color:{T.MUTED}; background:transparent;")
        return {"value": val, "caption": cap}

    # ---------------- generation ----------------
    def _new_quiz(self):
        self.seed = int(make_seed())
        try:
            qs = generate_quiz(self.topic_id, self.count, self.seed)
        except Exception:
            # 极其特殊情况下重抽一次，保持软件可用
            self.seed = int(make_seed()) + 1
            qs = generate_quiz(self.topic_id, self.count, self.seed)
        self.questions = qs
        self.answers = [None] * len(qs)
        self.current = 0
        for tid, b in self.topic_buttons.items():
            b.setChecked(tid == self.topic_id)
        for n, b in self.count_buttons.items():
            b.setChecked(n == self.count)
        self._render_question()
        self._update_stats()
        self.scroll.verticalScrollBar().setValue(0)
        self.notify.emit(f"已生成 {self.count} 道{self._topic_label()}练习题。")

    def _topic_label(self) -> str:
        return next((t["label"] for t in TOPICS if t["id"] == self.topic_id), "")

    def _select_topic(self, tid: str):
        if tid == self.topic_id:
            return
        self.topic_id = tid
        self._new_quiz()

    def _select_count(self, n: int):
        if n == self.count:
            return
        self.count = n
        self._new_quiz()

    def _toggle_key(self):
        self.show_key = not self.show_key
        self.key_btn.setText("隐藏答案解析" if self.show_key else "显示答案解析")
        # 切换 secondary / soft 的视觉
        self.key_btn.setProperty("variant", "soft" if self.show_key else "secondary")
        self.key_btn.style().unpolish(self.key_btn)
        self.key_btn.style().polish(self.key_btn)
        self._render_feedback()
        self.notify.emit("已显示答案解析，导出试卷时会同时包含答案与解析。" if self.show_key else "已隐藏答案解析，导出试卷时为纯题目版。")

    # ---------------- render ----------------
    def _render_question(self):
        q = self.questions[self.current]
        total = len(self.questions)
        lab = self._topic_label()
        self.topic_pill.setText(lab)
        self.qnumber.setText(f"第 {self.current + 1} / {total} 题")
        self.seed_label.setText(f"试卷编号 {self.seed % 1000000:06d}")
        self.prompt_label.setText(q["prompt"])
        self.progress.set_value((self.current + 1) / max(1, total))
        while self.options_box.count():
            item = self.options_box.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self.option_buttons = []
        chosen = self.answers[self.current]
        for i, text in enumerate(q["options"]):
            ob = OptionCard(i, text)
            ob.clicked.connect(lambda _=False, idx=i: self._answer(idx))
            if chosen is not None:
                if i == q["answer"]:
                    ob.set_state("correct")
                elif i == chosen:
                    ob.set_state("wrong")
                else:
                    ob.set_state("muted")
                ob.setEnabled(False)
            self.options_box.addWidget(ob)
            self.option_buttons.append(ob)
        self._render_feedback()
        self._update_nav()

    def _render_feedback(self):
        q = self.questions[self.current]
        chosen = self.answers[self.current]
        answer_letter = LETTERS[q["answer"]]
        if chosen is None and not self.show_key:
            self.feedback_box.hide()
            return
        self.feedback_box.show()
        if chosen is None:
            # 教师主动显示答案而学生尚未作答
            self.feedback_title.setText(f"教师参考 · 正确答案：{answer_letter}")
            self.feedback_title.setStyleSheet(f"color:{T.GOLD}; background:transparent;")
            self.feedback_box.setStyleSheet(f"QFrame {{ background:{T.GOLD_SOFT}; border:1px solid #EAD5A2; border-radius:11px; }}")
            prefix = ""
        elif chosen == q["answer"]:
            self.feedback_title.setText("✓  回答正确")
            self.feedback_title.setStyleSheet(f"color:{T.SUCCESS}; background:transparent;")
            self.feedback_box.setStyleSheet(f"QFrame {{ background:{T.SUCCESS_SOFT}; border:1px solid #9ED9C4; border-radius:11px; }}")
            prefix = ""
        else:
            self.feedback_title.setText(f"×  回答错误 · 正确答案是 {answer_letter}")
            self.feedback_title.setStyleSheet(f"color:{T.DANGER}; background:transparent;")
            self.feedback_box.setStyleSheet(f"QFrame {{ background:{T.DANGER_SOFT}; border:1px solid #F0B8B0; border-radius:11px; }}")
            prefix = ""
        self.feedback_text.setText(prefix + "解析：" + q.get("explanation", ""))

    def _answer(self, idx: int):
        if self.answers[self.current] is not None:
            return
        q = self.questions[self.current]
        self.answers[self.current] = idx
        for i, ob in enumerate(self.option_buttons):
            ob.setEnabled(False)
            if i == q["answer"]:
                ob.set_state("correct")
            elif i == idx:
                ob.set_state("wrong")
            else:
                ob.set_state("muted")
        self._render_feedback()
        self._update_nav()
        self._update_stats()
        if idx == q["answer"]:
            self.notify.emit("回答正确，继续保持！")
        else:
            self.notify.emit(f"这题选错了，正确答案是 {LETTERS[q['answer']]}。看看解析再继续。")

    def _update_nav(self):
        total = len(self.questions)
        self.prev_btn.setEnabled(self.current > 0)
        answered = self.answers[self.current] is not None
        is_last = self.current == total - 1
        if is_last and answered:
            self.next_btn.setText("再练一组 ↻")
        elif is_last:
            self.next_btn.setText("完成本组 →")
        else:
            self.next_btn.setText("下一题 →")
        self.next_btn.setEnabled(answered)
        self.nav_hint.setText("已作答，可继续下一题。" if answered and not is_last else (
            "已答完，看看统计，或再练一组。" if answered and is_last else "选择一个选项即可提交，提交后立即查看反馈。"))
        self.prev_btn.setEnabled(self.current > 0)

    def _update_stats(self):
        total = len(self.questions)
        answered = sum(a is not None for a in self.answers)
        correct = sum(1 for a, q in zip(self.answers, self.questions) if a is not None and a == q["answer"])
        self.stat_answered["value"].setText(f"{answered}/{total}")
        self.stat_correct["value"].setText(str(correct))
        self.stat_accuracy["value"].setText("—" if answered == 0 else f"{round(correct / answered * 100)}%")
        if answered == 0:
            self.status_pill.setText("进行中")
            self._style_pill(self.status_pill, T.ACCENT_SOFT, T.ACCENT_PRESS)
            self.stats_msg.setText("尚未开始作答。点击选项，立即检验理解。")
        elif answered == total:
            self.status_pill.setText("已完成")
            self._style_pill(self.status_pill, T.SUCCESS_SOFT, T.SUCCESS)
            self.stats_msg.setText(f"本组练习已完成，答对 {correct}/{total} 题。可导出试卷，或换一组题再练一次。")
        else:
            self.status_pill.setText("进行中")
            self._style_pill(self.status_pill, T.ACCENT_SOFT, T.ACCENT_PRESS)
            self.stats_msg.setText(f"已作答 {answered} 题，答对 {correct} 题。继续按自己的节奏完成本组练习。")
        self.stats_card.adjustSize()
        self._update_nav()

    def _style_pill(self, p: QLabel, bg: str, fg: str):
        p.setStyleSheet(f"background:{bg}; color:{fg}; border-radius:11px; padding:4px 10px; font-weight:600; font-size:9.2pt;")

    def _prev(self):
        if self.current > 0:
            self.current -= 1
            self._render_question()
            self._update_stats()

    def _next(self):
        if self.answers[self.current] is None:
            return
        total = len(self.questions)
        if self.current == total - 1:
            # 最后一题：完成或再练一组
            if all(a is not None for a in self.answers):
                self._new_quiz()
            return
        self.current += 1
        self._render_question()
        self._update_stats()
        self.scroll.verticalScrollBar().setValue(0)

    # ---------------- export ----------------
    def _default_export_path(self) -> str:
        folder = Path.home() / "Documents"
        if not folder.exists():
            folder = Path.home()
        return str(folder / f"67函数-{self._topic_label()}-随堂小测.html")

    def _export_quiz_dialog(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "导出可打印试卷", self._default_export_path(), "网页试卷 (*.html)"
        )
        if not path:
            return
        if not Path(path).suffix:
            path += ".html"
        self.export_html_to(path)

    def export_html_to(self, path: str) -> bool:
        try:
            html_text = build_quiz_html(self._topic_label(), self.questions, self.show_key)
            Path(path).write_text(html_text, encoding="utf-8", newline="\n")
            self.notify.emit(f"试卷已导出：{Path(path).name}")
            return True
        except Exception as exc:
            self.notify.emit(f"导出失败：{exc}")
            return False

    # ---------------- responsive ----------------
    def resizeEvent(self, event):
        super().resizeEvent(event)
        w = event.size().width()
        stacked = w < 900
        if stacked != self._stacked:
            self._stacked = stacked
            self.body_layout.setDirection(QBoxLayout.Direction.TopToBottom if stacked else QBoxLayout.Direction.LeftToRight)
            self.body_layout.setSpacing(14 if stacked else 16)
            if stacked:
                self.left.setMinimumWidth(0)
                self.left.setMaximumWidth(16777215)
                self.left.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
                self.body_layout.setStretchFactor(self.left, 0)
                self.left_layout.setDirection(QBoxLayout.Direction.LeftToRight)
            else:
                self.left.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Maximum)
                self.left.setFixedWidth(300 if w >= 1040 else 284)
                self.body_layout.setStretchFactor(self.left, 0)
                self.left_layout.setDirection(QBoxLayout.Direction.TopToBottom)
        compact = w < 960
        if compact != self._compact:
            self._compact = compact
            m = 22 if compact else 28
            self.root.setContentsMargins(m, 18 if compact else 22, m, 22)
            self.title_label.setFont(T.ui(22 if compact else 25.5, 700))
            self.subtitle.setFont(T.ui(9.2 if compact else 9.7, 400))
            self.key_btn.setText(("隐藏答案" if self.show_key else "显示答案") if compact else ("隐藏答案解析" if self.show_key else "显示答案解析"))
            self.export_btn.setText("导出试卷" if compact else "导出可打印试卷")
            self.export_btn.setMinimumWidth(92 if compact else 132)
            self.key_btn.setMinimumWidth(88 if compact else 118)
            self.q_layout.setContentsMargins(20 if compact else 24, 20 if compact else 24, 20 if compact else 24, 20 if compact else 24)
            self.prompt_label.setFont(T.ui(13.5 if compact else 14.4, 700))

    def on_show(self):
        self.scroll.verticalScrollBar().setValue(0)
