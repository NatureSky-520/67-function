"""教学内容：12 个函数图库示例、随堂练习题目生成、可打印 HTML 练习卷。"""

from __future__ import annotations

import html
import random
from typing import Callable, Dict, List, Tuple


DEFAULT_PARAMS = {"a": 1.5, "b": 1.0, "c": 0.0, "d": 0.5}
PARAM_NAMES = ("a", "b", "c", "d")

CATEGORIES = ["全部", "一次与二次", "幂与反比例", "三角函数", "指对与综合"]


def _view(cx=0.0, cy=0.5, xhalf=8.5):
    return {"cx": float(cx), "cy": float(cy), "xhalf": float(xhalf)}


PRESETS = [
    {
        "id": "linear", "title": "一次函数", "category": "一次与二次", "tag": "斜率与截距",
        "functions": ["1.2*x - 2"], "params": dict(DEFAULT_PARAMS), "view": _view(),
        "intro": "从匀速行程、阶梯水价等情境出发，让学生看到一次函数的图像是一条直线，并从图像读取斜率与截距。",
        "questions": ["这条直线与 x 轴、y 轴的交点分别在哪里？", "把系数 1.2 改为 −1 或 0，图像会怎样变化？", "如果在表达式后加上参数 d，直线会发生什么平移？"],
        "hint": "与 y 轴交于 (0, −2)；令 y = 0 得 x = 5/3。k > 0 时 y 随 x 增大而增大；k < 0 时相反；k = 0 时为水平直线。",
    },
    {
        "id": "quadratic", "title": "二次函数 · 顶点式", "category": "一次与二次", "tag": "开口、顶点与对称轴",
        "functions": ["a*(x - c)^2 + d"], "params": {"a": 0.5, "b": 1.0, "c": 1.0, "d": -2.0}, "view": _view(0, 0.5, 8.5),
        "intro": "拖动 a、c、d，观察二次函数图像的变化。把代数式、表格与图像联系起来，理解顶点式 y = a(x − h)² + k 中的参数意义。",
        "questions": ["函数的顶点坐标和对称轴分别是什么？", "把 a 从 0.5 调成 −0.5，开口方向和最值怎样变化？", "改变 c 和 d，图像分别发生怎样的平移？"],
        "hint": "顶点为 (1, −2)，对称轴是直线 x = 1。a > 0 开口向上，a < 0 开口向下；c 影响左右平移，d 影响上下平移。",
    },
    {
        "id": "reciprocal", "title": "反比例函数", "category": "幂与反比例", "tag": "双曲线与渐近线",
        "functions": ["a/x"], "params": {"a": 2.0, "b": 1.0, "c": 0.0, "d": 0.5}, "view": _view(0, 0, 8.5),
        "intro": "从“路程一定时，速度与时间的关系”引入反比例函数，借助滑块讨论比例系数对双曲线位置的影响。",
        "questions": ["函数 y = 2/x 的定义域是什么？图像经过哪几个象限？", "把 a 从 2 改成 −2，图像位置怎样变化？", "能否找到一点，使 x 不断增大时 y 也越来越大？"],
        "hint": "定义域 x ≠ 0。a > 0 时图像在第一、三象限，在每一个象限内 y 随 x 增大而减小；a < 0 时在第二、四象限。",
    },
    {
        "id": "absolute", "title": "绝对值函数", "category": "幂与反比例", "tag": "折线、对称与平移",
        "functions": ["a*abs(x - c) + d"], "params": {"a": 1.0, "b": 1.0, "c": 0.0, "d": -1.5}, "view": _view(0, 0.5, 8.5),
        "intro": "由 y = |x| 出发，通过 a、c、d 三个参数观察“V”形折线的开口、对称轴与顶点怎样变化。",
        "questions": ["图像的折点和对称轴分别在哪里？", "a 取负数时图像会怎样？|a| 的大小对开口有什么影响？", "你能写出这个函数的分段形式吗？"],
        "hint": "当前折点为 (0, −1.5)，对称轴为 x = 0。a 决定开口方向和“宽窄”，c、d 决定左右、上下平移。分段形式：当 x ≥ 0 时 y = x − 1.5；当 x < 0 时 y = −x − 1.5。",
    },
    {
        "id": "cubic", "title": "三次函数", "category": "幂与反比例", "tag": "奇偶性与极值",
        "functions": ["a*x^3 - x"], "params": {"a": 1.0, "b": 1.0, "c": 0.0, "d": 0.5}, "view": _view(0, 0, 2.4),
        "intro": "观察三次函数 y = ax³ − x 的“波浪”形状：它有几个零点？图像是否关于原点对称？极值点会在哪里？",
        "questions": ["利用解析式验证：这个函数是奇函数吗？", "图像与 x 轴有几个交点？分别在哪里？", "把 a 调大或调小，极值点的个数会改变吗？"],
        "hint": "f(−x) = −f(x)，是奇函数。当前 a = 1 时零点为 0、1、−1。当 a > 0 时有两个极值点；a ≤ 0 时函数单调递减，无极值。",
    },
    {
        "id": "sine", "title": "正弦型函数", "category": "三角函数", "tag": "振幅、周期与平衡位置",
        "functions": ["a*sin(b*x+c)+d"], "params": dict(DEFAULT_PARAMS), "view": _view(0, 0.5, 8.5),
        "intro": "借助参数动画观察 a·sin(bx + c) + d 的波形变化，把“振幅、周期、初相、竖直平移”变成看得见的图像。",
        "questions": ["从图像读出振幅、周期和平衡位置（最高点与最低点的中点）的纵坐标。", "只改变 b，周期怎样变化？只改变 d，图像怎样移动？", "只改变 c，图像与 y = a·sin(bx) + d 有什么关系？"],
        "hint": "振幅为 |a| = 1.5，周期 T = 2π/b = 2π，平衡位置为 y = d = 0.5；值域为 [d − |a|, d + |a|] = [−1, 2]。",
    },
    {
        "id": "sincos", "title": "正弦与余弦", "category": "三角函数", "tag": "同图比较与相位平移",
        "functions": ["sin(x)", "cos(x)"], "params": dict(DEFAULT_PARAMS), "view": _view(0, 0, 8.5),
        "intro": "把 y = sin x 与 y = cos x 画在同一坐标系中，引导学生从图像发现二者的平移关系和交点规律。",
        "questions": ["两条曲线与 y 轴的交点分别是什么？", "cos x 的图像能否由 sin x 的图像平移得到？平移多少？", "在一个周期内，两个图像有几个交点？"],
        "hint": "cos x = sin(x + π/2)，将 y = sin x 的图像向左平移 π/2 个单位可得 y = cos x；两图像交点满足 sin x = cos x，即 tan x = 1。",
    },
    {
        "id": "tangent", "title": "正切函数", "category": "三角函数", "tag": "周期、定义域与渐近线",
        "functions": ["tan(x)"], "params": dict(DEFAULT_PARAMS), "view": _view(0, 0, 6.2),
        "intro": "正切函数的图像由许多支互不相连的曲线组成。拖动或缩放图像，找出竖直渐近线，理解定义域与周期的关系。",
        "questions": ["在图中找出两条竖直渐近线，并写出它们的方程。", "函数 y = tan x 的定义域和最小正周期分别是什么？", "正切函数在整个定义域上是增函数吗？"],
        "hint": "定义域 x ≠ π/2 + kπ（k ∈ Z），最小正周期为 π；图像在每一个单调区间 (−π/2 + kπ, π/2 + kπ) 内递增，但在整个定义域上不是增函数。",
    },
    {
        "id": "exponential", "title": "指数函数", "category": "指对与综合", "tag": "定点、单调性与增长速度",
        "functions": ["2^x"], "params": dict(DEFAULT_PARAMS), "view": _view(0, 2, 6.5),
        "intro": "从细胞分裂、复利等情境引出 y = 2^x，观察它在整个实数集上的取值变化，并与一次函数、二次函数的增长比较。",
        "questions": ["函数 y = 2^x 的图像经过哪个定点？为什么？", "它的定义域、值域和单调性分别是什么？", "当 x 越来越大时，图像的增长速度有什么特点？"],
        "hint": "2^0 = 1，所以图像经过 (0, 1)。定义域为 R，值域为 (0, +∞)，在 R 上单调递增；底数大于 1 时，指数增长的速度会越来越快。",
    },
    {
        "id": "logarithm", "title": "对数函数", "category": "指对与综合", "tag": "定义域、定点与反函数",
        "functions": ["a*ln(x)+d"], "params": {"a": 1.0, "b": 1.0, "c": 0.0, "d": 0.0}, "view": _view(3, 0.5, 7.5),
        "intro": "对数函数与指数函数互为反函数。观察 y = ln x 的图像，讨论它的定义域、值域、定点以及与指数函数图像的对称关系。",
        "questions": ["函数 y = ln x 的定义域是什么？为什么 x 不能取 0 或负数？", "图像经过哪个定点？当 0 < x < 1 时，函数值的正负如何？", "把 a 改为 −1，图像怎样变化？它与 y = ln x 关于哪条直线对称？"],
        "hint": "定义域 (0, +∞)，值域 R，过定点 (1, 0)，在定义域上单调递增；y = ln x 与 y = e^x 的图像关于直线 y = x 对称。",
    },
    {
        "id": "power", "title": "幂函数", "category": "幂与反比例", "tag": "指数对定义域的影响",
        "functions": ["x^a"], "params": {"a": 0.5, "b": 1.0, "c": 0.0, "d": 0.5}, "view": _view(3, 1.5, 6.5),
        "intro": "改变幂指数 a，考察 y = x^a 在不同取值下的定义域、奇偶性与图像形状，建立对幂函数的整体认识。",
        "questions": ["当 a = 1/2 时，定义域是什么？图像位于第几象限？", "把 a 改为 2、3、−1，图像分别有什么特征？", "哪些幂函数是奇函数？哪些是偶函数？"],
        "hint": "a = 1/2 时定义域为 [0, +∞)；a = 2 时为偶函数；a = 3 时为奇函数；a = −1 时定义域为 x ≠ 0，图像是双曲线。",
    },
    {
        "id": "growth", "title": "增长比较：2^x 与 x²", "category": "指对与综合", "tag": "指数增长与幂增长",
        "functions": ["2^x", "x^2"], "params": dict(DEFAULT_PARAMS), "view": _view(3, 4, 7.0),
        "intro": "把指数函数 y = 2^x 与幂函数 y = x² 放在同一坐标系里，比较二者在不同区间上的大小关系，避免“指数函数永远更大”的误判。",
        "questions": ["分别计算 x = 2、4 时两个函数的值，你发现了什么？", "在 x > 0 的范围内，何时 2^x > x²？何时 2^x < x²？", "如果把 2^x 的底数改小（如 1.5），交点会怎样变化？"],
        "hint": "当 x = 2 时，2² = 2² = 4；当 x = 4 时，2⁴ = 4² = 16。0 < x < 2 时 2^x > x²；2 < x < 4 时 2^x < x²；x > 4 时 2^x > x²。",
    },
]

PRESET_BY_ID = {p["id"]: p for p in PRESETS}

QUICK_EXAMPLES = [
    {"label": "正弦型函数", "preset_id": "sine"},
    {"label": "二次函数（顶点式）", "preset_id": "quadratic"},
    {"label": "反比例函数", "preset_id": "reciprocal"},
    {"label": "绝对值函数", "preset_id": "absolute"},
    {"label": "指数函数", "preset_id": "exponential"},
    {"label": "对数函数", "preset_id": "logarithm"},
    {"label": "正切函数", "preset_id": "tangent"},
]


# ---------------------------------------------------------------------------
# 随堂练习题库
# ---------------------------------------------------------------------------

TOPICS = [
    {"id": "quadratic", "label": "二次函数", "short": "二次"},
    {"id": "trig", "label": "三角函数", "short": "三角"},
    {"id": "explog", "label": "指数与对数", "short": "指对"},
    {"id": "concept", "label": "函数概念", "short": "概念"},
]
TOPIC_BY_ID = {t["id"]: t for t in TOPICS}

_SUPERS = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
_SUBS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def sup(n: int) -> str:
    return str(n).translate(_SUPERS)


def sub(n: int) -> str:
    return str(n).translate(_SUBS)


def _sgn_const(c: int) -> str:
    """返回 ' + c' 或 ' − c' 的字符串；c 为 0 时返回空串。"""
    if c == 0:
        return ""
    return (" + " if c >= 0 else " − ") + str(abs(c))


def _linear(coef: int, const: int, var: str = "x") -> str:
    if coef == 0:
        return str(const)
    if coef == 1:
        left = var
    elif coef == -1:
        left = "−" + var
    else:
        left = str(coef) + var
    if const == 0:
        return left
    return left + _sgn_const(const)


def _make(rng: random.Random, prompt: str, correct: str, wrong_candidates: List[str], explanation: str) -> Dict:
    wrong: List[str] = []
    for w in wrong_candidates:
        w = str(w)
        if w != str(correct) and w not in wrong:
            wrong.append(w)
    if len(wrong) < 3:
        raise ValueError("选项不足：" + prompt)
    picked = rng.sample(wrong, 3)
    options = [str(correct)] + picked
    rng.shuffle(options)
    return {"prompt": prompt, "options": options, "answer": options.index(str(correct)), "explanation": explanation}


# ---- 二次函数 ----

def _q_axis(rng):
    p = rng.randint(1, 5)
    q = rng.randint(-5, 5)
    prompt = f"二次函数 f(x) = x² − {2 * p}x{_sgn_const(q)} 的图像，其对称轴是（　）"
    correct = f"直线 x = {p}"
    wrong = [f"直线 x = −{p}", f"直线 x = {2 * p}", f"直线 x = {q}", f"直线 x = {q - p}", "y 轴"]
    return _make(rng, prompt, correct, wrong, f"二次函数 f(x) = ax² + bx + c 的对称轴为 x = −b/(2a)。这里 a = 1，b = −{2 * p}，所以对称轴为直线 x = {p}。")


def _q_vertex(rng):
    a = rng.choice([1, 2, -1, -2])
    h = rng.choice([-3, -2, -1, 1, 2, 3])
    k = rng.choice([-3, -2, -1, 1, 2, 3])
    if h > 0:
        left = f"(x − {h})²"
    else:
        left = f"(x + {abs(h)})²"
    if a == 1:
        expr = left + _sgn_const(k)
    elif a == -1:
        expr = "−" + left + _sgn_const(k)
    else:
        expr = f"{a}{left}{_sgn_const(k)}"
    prompt = f"二次函数 f(x) = {expr} 的图像顶点坐标是（　）"
    correct = f"({h}, {k})"
    wrong = [f"(−{h}, {k})" if h > 0 else f"({abs(h)}, {k})", f"({h}, {-k})", f"({-h}, {-k})", f"({k}, {h})"]
    return _make(rng, prompt, correct, wrong, f"顶点式 y = a(x − h)² + k 的顶点坐标是 (h, k)。这里 h = {h}，k = {k}，所以顶点为 ({h}, {k})。")


def _q_min(rng):
    p = rng.randint(1, 4)
    q = rng.randint(-4, 5)
    value = q - p * p
    prompt = f"二次函数 f(x) = x² − {2 * p}x{_sgn_const(q)} 的最小值是（　）"
    correct = str(value)
    wrong = [str(q), str(q + p * p), str(p * p), str(value - 1), str(q - p), str(value + p)]
    explanation = f"配方得 f(x) = (x − {p})² {_sgn_const(q - p * p)}，所以当 x = {p} 时取得最小值 {value}。"
    return _make(rng, prompt, correct, wrong, explanation)


def _q_roots(rng):
    p = rng.randint(1, 4)
    q = rng.choice([-3, -2, -1, 0, 1, 2, 3])
    left = f"(x − {p})²"
    expr = left if q == 0 else left + _sgn_const(q)
    prompt = f"函数 f(x) = {expr} 的零点个数是（　）"
    count = 2 if q < 0 else (1 if q == 0 else 0)
    correct = f"{count} 个"
    wrong = [x for x in ["0 个", "1 个", "2 个", "3 个", "4 个"] if x != correct]
    if q > 0:
        explanation = f"令 (x − {p})² {_sgn_const(q)} = 0，得 (x − {p})² = {-q}。右边为负数，平方不可能为负，所以没有零点。"
    elif q == 0:
        explanation = f"令 (x − {p})² = 0，得 x = {p}，这是二重零点，所以零点只有 1 个。"
    else:
        explanation = f"令 (x − {p})² = {-q}，开方得 x − {p} = ±√{-q}，有两个不同的实根，所以有 2 个零点。"
    return _make(rng, prompt, correct, wrong, explanation)


def _q_shift(rng):
    h = rng.randint(1, 4)
    k = rng.randint(1, 4)
    prompt = f"将抛物线 y = x² 向右平移 {h} 个单位，再向上平移 {k} 个单位，所得抛物线的解析式是（　）"
    correct = f"y = (x − {h})² + {k}"
    wrong = [f"y = (x + {h})² + {k}", f"y = (x − {h})² − {k}", f"y = (x + {h})² − {k}", f"y = (x + {k})² + {h}"]
    explanation = f"图像左右平移遵循“左加右减”，上下平移遵循“上加下减”。向右平移 {h} 得 y = (x − {h})²，再向上平移 {k} 得 y = (x − {h})² + {k}。"
    return _make(rng, prompt, correct, wrong, explanation)


# ---- 三角函数 ----

def _t_period(rng):
    w = rng.choice([1, 2, 3, 4])
    period_map = {1: "2π", 2: "π", 3: "2π/3", 4: "π/2"}
    correct = period_map[w]
    func = "y = sin x" if w == 1 else f"y = sin({w}x)"
    prompt = f"函数 {func} 的最小正周期是（　）"
    wrong = [v for v in ["2π", "π", "π/2", "2π/3", "4π", "π/3", "3π"] if v != correct]
    return _make(rng, prompt, correct, wrong, f"对于 y = A sin(ωx + φ)（A > 0，ω > 0），最小正周期 T = 2π/ω。这里 ω = {w}，所以 T = {correct}。")


def _t_max(rng):
    amp = rng.randint(2, 5)
    d = rng.randint(-3, 3)
    if d == 0:
        d = 1
    correct = str(amp + d)
    wrong = [str(d - amp), str(amp - d), str(amp * d), str(amp + d + 2), str(amp), str(d)]
    if d > 0:
        expr = f"{amp} sin x + {d}"
    else:
        expr = f"{amp} sin x − {abs(d)}"
    prompt = f"函数 y = {expr} 的最大值是（　）"
    explanation = f"因为 −1 ≤ sin x ≤ 1，所以当 sin x = 1 时，y = {amp} sin x {'+' if d > 0 else '−'} {abs(d)} 取得最大值 {amp + d}。"
    return _make(rng, prompt, correct, wrong, explanation)


def _t_shift(rng):
    direction = rng.choice(["左", "右"])
    denom = rng.choice([3, 4, 6])
    if denom == 3:
        amount = "π/3"
    elif denom == 4:
        amount = "π/4"
    else:
        amount = "π/6"
    sign_correct = "+" if direction == "左" else "−"
    sign_wrong = "−" if direction == "左" else "+"
    correct = f"y = sin(x {sign_correct} {amount})"
    wrong = [f"y = sin(x {sign_wrong} {amount})", f"y = sin x {sign_correct} {amount}", f"y = sin({denom}x)", f"y = cos(x {sign_correct} {amount})"]
    prompt = f"将函数 y = sin x 的图像向{direction}平移 {amount} 个单位长度，所得图像对应的函数解析式为（　）"
    explanation = f"图像左右平移遵循“左加右减”，平移只改变 x：向{direction}平移 {amount} 个单位，得到 {correct}。"
    return _make(rng, prompt, correct, wrong, explanation)


_TRIG_VALUES = [
    ("sin(π/6)", "1/2"), ("cos(π/3)", "1/2"), ("tan(π/4)", "1"), ("sin(π/2)", "1"),
    ("cos(π)", "−1"), ("sin(π/3)", "√3/2"), ("cos(π/6)", "√3/2"), ("tan(π/3)", "√3"),
    ("sin(π/4)", "√2/2"), ("cos(π/4)", "√2/2"), ("sin(0)", "0"), ("cos(π/2)", "0"),
]


def _t_value(rng):
    expr, val = rng.choice(_TRIG_VALUES)
    pool = ["1/2", "√2/2", "√3/2", "−√3/2", "−1/2", "1", "−1", "√3", "−√3", "0"]
    wrong = [x for x in pool if x != val]
    prompt = f"特殊角三角函数值：{expr} =（　）"
    return _make(rng, prompt, val, wrong, f"由特殊角三角函数值可知：{expr} = {val}。")


def _t_monotonic(rng):
    correct = "[0, π/2]"
    wrong = ["[π/2, π]", "[π, 3π/2]", "[π/2, 3π/2]", "[π/3, 2π/3]"]
    rng.shuffle(wrong)
    return _make_direct(rng, "函数 y = sin x 在下列哪个区间上单调递增？", correct, wrong, "由 y = sin x 的图像可知，它在 [0, π/2] 上单调递增；在 [π/2, 3π/2] 上单调递减，而 [π/2, π]、[π, 3π/2]、[π/3, 2π/3] 上都不是单调递增。")


def _make_direct(rng, prompt, correct, wrong, explanation):
    options = [correct] + list(wrong)
    rng.shuffle(options)
    return {"prompt": prompt, "options": options, "answer": options.index(correct), "explanation": explanation}


# ---- 指数与对数 ----

def _e_solve(rng):
    a = rng.choice([2, 3])
    p = rng.choice([2, 3, 4])
    value = a ** p
    prompt = f"方程 {a}^x = {value} 的解为 x =（　）"
    correct = str(p)
    wrong = [str(p - 1), str(p + 1), str(value), str(a * p), str(a + p)]
    return _make(rng, prompt, correct, wrong, f"因为 {a}{sup(p)} = {value}，根据指数函数的定义，x = {p}。")


def _e_log_eval(rng):
    a = rng.choice([2, 3])
    p = rng.choice([2, 3, 4])
    value = a ** p
    prompt = f"log{sub(a)}({value}) 的值是（　）"
    correct = str(p)
    wrong = [str(p - 1), str(p + 1), str(value - a), str(a * p), str(value), "0"]
    return _make(rng, prompt, correct, wrong, f"因为 {a}{sup(p)} = {value}，所以 log{sub(a)}({value}) = {p}。")


def _e_point(rng):
    if rng.choice([True, False]):
        prompt = "不论底数 a 取何值（a > 0 且 a ≠ 1），函数 y = a^x 的图像一定经过点（　）"
        correct = "(0, 1)"
        wrong = ["(1, 0)", "(0, 0)", "(1, 1)", "(−1, 0)"]
        explanation = "因为 a^0 = 1，所以当 x = 0 时，无论底数 a 取何值都有 y = 1，图像恒过定点 (0, 1)。"
    else:
        prompt = "不论底数 a 取何值（a > 0 且 a ≠ 1），函数 y = log_a x 的图像一定经过点（　）"
        correct = "(1, 0)"
        wrong = ["(0, 1)", "(1, 1)", "(0, 0)", "(−1, 0)"]
        explanation = "因为 log_a 1 = 0，所以当 x = 1 时，无论底数 a 取何值都有 y = 0，图像恒过定点 (1, 0)。"
    return _make_direct(rng, prompt, correct, wrong, explanation)


def _e_domain(rng):
    c = rng.choice([-4, -3, -2, -1, 1, 2, 3, 4])
    inner = f"x − {c}" if c > 0 else f"x + {abs(c)}"
    expr = f"log₂({inner})"
    bound = f"x > {c}" if c > 0 else f"x > −{abs(c)}"
    prompt = f"函数 y = {expr} 的定义域是（　）"
    correct = bound
    wrong = [bound.replace(">", "≥"), f"x < {c}" if c > 0 else f"x < −{abs(c)}", f"x ≠ {c}" if c > 0 else f"x ≠ −{abs(c)}", "x ∈ R"]
    return _make(rng, prompt, correct, wrong, f"对数的真数必须大于 0，所以 {inner} > 0，解得 {bound}。")


def _e_compare(rng):
    base = rng.choice([2, 3])
    vals = [0.2, 0.3, 0.5, 0.7, 1.0, 1.5, 2.0, 2.5]
    # 直接抽取两个不同的指数并排序，避免抽到最大值后无更大的数可选。
    r, s = sorted(rng.sample(vals, 2))
    rs = str(r).rstrip("0").rstrip(".")
    ss = str(s).rstrip("0").rstrip(".")
    prompt = f"已知 a = {base}^{rs}，b = {base}^{ss}，则 a 与 b 的大小关系是（　）"
    correct = "a < b"
    wrong = ["a > b", "a = b", "无法确定"]
    return _make_direct(rng, prompt, correct, wrong, f"因为底数 {base} > 1，指数函数 y = {base}^x 在 R 上单调递增；又 {rs} < {ss}，所以 {base}^{rs} < {base}^{ss}，即 a < b。")


# ---- 函数概念 ----

def _c_value(rng):
    p = rng.randint(2, 5)
    q = rng.randint(-4, 4)
    if q == 0:
        q = -2
    m = rng.randint(2, 5)
    correct = str(p * m + q)
    wrong = [str(p * m - q), str(p * m), str(p * m + p * q), str(p * (m + 1) + q), str(p * m + q + 1), str(p * m + q - 1)]
    prompt = f"已知 f(x) = {_linear(p, q)}，则 f({m}) =（　）"
    explanation = f"把 x = {m} 代入解析式：f({m}) = {p} × {m} + ({q}) = {correct}。" if q < 0 else f"把 x = {m} 代入解析式：f({m}) = {p} × {m} + {q} = {correct}。"
    return _make(rng, prompt, correct, wrong, explanation)


def _c_domain(rng):
    a = rng.choice([-4, -3, -2, -1, 1, 2, 3, 4])
    if rng.choice([True, False]):
        inner = f"x − {a}" if a > 0 else f"x + {abs(a)}"
        correct = f"x ≥ {a}" if a > 0 else f"x ≥ −{abs(a)}"
        wrong = [correct.replace("≥", ">"), f"x ≤ {a}" if a > 0 else f"x ≤ −{abs(a)}", f"x ≠ {a}" if a > 0 else f"x ≠ −{abs(a)}", "x ∈ R"]
        prompt = f"函数 f(x) = √({inner}) 的定义域是（　）"
        explanation = f"二次根式有意义，被开方数必须大于或等于 0：{inner} ≥ 0，解得 {correct}。"
    else:
        inner = f"x − {a}" if a > 0 else f"x + {abs(a)}"
        correct = f"x ≠ {a}" if a > 0 else f"x ≠ −{abs(a)}"
        wrong = [correct.replace("≠", ">"), correct.replace("≠", "≥"), correct.replace("≠", "<"), "x ∈ R"]
        prompt = f"函数 f(x) = 1 / ({inner}) 的定义域是（　）"
        explanation = f"分母不能为 0，所以 {inner} ≠ 0，解得 {correct}。"
    return _make(rng, prompt, correct, wrong, explanation)


def _c_parity(rng):
    want_odd = rng.choice([True, False])
    odd = ["x³", "x", "sin x", "1/x"]
    even = ["x²", "|x|", "cos x", "x⁴ + 1"]
    if want_odd:
        correct = rng.choice(odd)
        wrong_pool = even + ["x² + x", "x + 1"]
        prompt = "下列函数中，为奇函数的是（　）"
        explanation = f"对于函数 f(x) = {correct}，其定义域关于原点对称，且 f(−x) = −f(x) 恒成立，所以它是奇函数。"
    else:
        correct = rng.choice(even)
        wrong_pool = odd + ["x² + x", "x + 1"]
        prompt = "下列函数中，为偶函数的是（　）"
        explanation = f"对于函数 f(x) = {correct}，其定义域关于原点对称，且 f(−x) = f(x) 恒成立，所以它是偶函数。"
    return _make(rng, prompt, correct, wrong_pool, explanation)


def _c_same(rng):
    prompt = "下列各组函数中，表示同一函数的是（　）"
    correct = "f(x) = |x| 与 g(x) = √(x²)"
    wrong = ["f(x) = x 与 g(x) = x² / x", "f(x) = x 与 g(x) = (√x)²", "f(x) = 1 与 g(x) = x⁰"]
    explanation = "同一函数要求定义域和对应关系都相同。g(x) = √(x²) = |x|，定义域均为 R，对应关系相同；其余各组定义域不同（例如 x²/x 中 x ≠ 0）。"
    return _make_direct(rng, prompt, correct, wrong, explanation)


def _c_piecewise(rng):
    b = rng.randint(-3, 3)
    c = rng.randint(-3, 4)
    m = rng.randint(1, 4)
    upper = _linear(2, b)
    lower = _linear(-1, c)
    prompt = f"已知分段函数 f(x)：当 x ≥ 0 时，f(x) = {upper}；当 x < 0 时，f(x) = {lower}。则 f(−{m}) =（　）"
    correct = str(m + c)
    value = m + c
    wrong = [str(-2 * m + b), str(m - c), str(value + 1), str(-m + c), str(c - m),
             str(value - 1), str(value + 2), str(-value), str(c)]
    explanation = f"因为 −{m} < 0，所以代入当 x < 0 时的解析式 f(x) = {lower}，得 f(−{m}) = −(−{m}) {_sgn_const(c)} = {m + c}。"
    return _make(rng, prompt, correct, wrong, explanation)


TOPIC_GENERATORS: Dict[str, List[Callable]] = {
    "quadratic": [_q_axis, _q_vertex, _q_min, _q_roots, _q_shift],
    "trig": [_t_period, _t_max, _t_shift, _t_value, _t_monotonic],
    "explog": [_e_solve, _e_log_eval, _e_point, _e_domain, _e_compare],
    "concept": [_c_value, _c_domain, _c_parity, _c_same, _c_piecewise],
}


def make_seed() -> int:
    return random.SystemRandom().randint(100000, 999999)


def generate_quiz(topic: str, count: int, seed: int) -> List[Dict]:
    """根据主题、题量、种子可复现地生成一组单选题。"""
    if topic not in TOPIC_GENERATORS:
        topic = "quadratic"
    count = max(1, min(20, int(count)))
    rng = random.Random(int(seed) * 131 + len(topic))
    gens = TOPIC_GENERATORS[topic]
    questions: List[Dict] = []
    seen = set()
    attempts = 0
    while len(questions) < count and attempts < count * 60:
        attempts += 1
        gen = gens[(len(questions) + attempts // 6) % len(gens)]
        q = gen(rng)
        if q["prompt"] in seen:
            continue
        seen.add(q["prompt"])
        q["topic"] = topic
        questions.append(q)
    # 题库理论上不会耗尽；极端情况下允许重复题型但更换参数重试
    while len(questions) < count:
        q = rng.choice(gens)(rng)
        q["topic"] = topic
        questions.append(q)
    return questions


# ---------------------------------------------------------------------------
# 可打印练习卷（自包含 HTML，无外部资源）
# ---------------------------------------------------------------------------

def build_quiz_html(topic_label: str, questions: List[Dict], include_key: bool = True) -> str:
    esc = html.escape
    q_blocks = []
    option_letters = "ABCDE"
    for i, q in enumerate(questions, 1):
        opts = []
        for j, opt in enumerate(q["options"]):
            opts.append(f'<div class="opt"><span class="letter">{option_letters[j]}</span><span>{esc(opt)}</span></div>')
        q_blocks.append(
            f'<div class="question"><div class="q-head"><span class="q-no">{i}</span><span class="q-text">{esc(q["prompt"])}</span></div>'
            f'<div class="options">{"".join(opts)}</div></div>'
        )
    key_blocks = []
    for i, q in enumerate(questions, 1):
        key_blocks.append(
            f'<div class="key-item"><span class="key-no">{i}</span><div><strong>{option_letters[q["answer"]]}．{esc(q["options"][q["answer"]])}</strong>'
            f'<p>{esc(q["explanation"])}</p></div></div>'
        )
    key_html = ""
    if include_key:
        key_html = f'<section class="key"><h2>参考答案与解析</h2>{"".join(key_blocks)}</section>'

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>67函数 · {esc(topic_label)}随堂练习</title>
<style>
  :root {{ --navy:#16263d; --orange:#f1774a; --paper:#fffdf9; --line:#e8e1d5; --ink:#1c2b3e; --muted:#748194; }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; background:#f3efe7; color:var(--ink); font-family:"Microsoft YaHei UI","Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif; line-height:1.65; }}
  .sheet {{ width: min(860px, calc(100% - 32px)); margin: 32px auto; background:var(--paper); border-radius:18px; padding: 46px 54px 40px; box-shadow: 0 16px 50px rgba(22,38,61,.10); }}
  header {{ display:flex; align-items:center; gap:18px; border-bottom:3px solid var(--navy); padding-bottom:18px; }}
  .logo {{ width:54px; height:54px; border-radius:15px; background:var(--navy); color:#fff7e8; font:800 31px/54px Arial,sans-serif; text-align:center; letter-spacing:-2px; flex:none; }}
  .brand {{ font-size:13px; color:var(--muted); letter-spacing:.16em; margin:0 0 4px; }}
  h1 {{ font-size:27px; margin:0; line-height:1.3; color:var(--navy); }}
  .meta {{ display:flex; gap:26px; margin:20px 0 26px; font-size:14px; color:#556274; flex-wrap:wrap; }}
  .meta span {{ border-bottom:1px solid #bfc5cb; padding:0 6px 3px; min-width:92px; display:inline-block; }}
  .tip {{ color:var(--muted); font-size:13px; margin:-10px 0 22px; }}
  .question {{ padding:16px 0 17px; border-bottom:1px dashed var(--line); break-inside:avoid; }}
  .q-head {{ display:flex; gap:12px; align-items:flex-start; }}
  .q-no {{ flex:none; width:29px; height:29px; border-radius:9px; background:#fff0e6; color:#b94b27; font:700 15px/29px "Bahnschrift",Arial,sans-serif; text-align:center; margin-top:1px; }}
  .q-text {{ font-size:16px; font-weight:600; }}
  .options {{ display:grid; grid-template-columns:1fr 1fr; gap:8px 18px; margin:12px 0 0 41px; }}
  .opt {{ display:flex; gap:9px; align-items:baseline; font-family:"Cambria Math","Cambria","Microsoft YaHei UI",sans-serif; font-size:15.5px; }}
  .letter {{ flex:none; width:23px; height:23px; border-radius:50%; border:1px solid #d9cfc0; text-align:center; line-height:21px; font:600 12px/21px "Microsoft YaHei UI",sans-serif; color:#58667a; font-family:"Microsoft YaHei UI",sans-serif; }}
  .key {{ margin-top:36px; padding-top:26px; border-top:3px solid var(--navy); }}
  .key h2 {{ font-size:21px; color:var(--navy); margin:0 0 16px; }}
  .key-item {{ display:flex; gap:12px; padding:9px 0; border-bottom:1px dashed var(--line); break-inside:avoid; }}
  .key-no {{ flex:none; width:25px; height:25px; border-radius:50%; background:var(--navy); color:#fff; font:600 12px/25px "Bahnschrift",Arial,sans-serif; text-align:center; }}
  .key-item strong {{ font-size:14px; color:#8a3d21; font-family:"Cambria Math","Microsoft YaHei UI",sans-serif; }}
  .key-item p {{ margin:3px 0 0; font-size:13.5px; color:#526072; }}
  footer {{ margin-top:28px; padding-top:12px; border-top:1px solid var(--line); color:var(--muted); font-size:12px; display:flex; justify-content:space-between; gap:12px; }}
  @media (max-width: 640px) {{ .sheet {{ padding:28px 22px; }} .options {{ grid-template-columns:1fr; margin-left:0; }} }}
  @media print {{
    @page {{ size:A4; margin:15mm 14mm; }}
    body {{ background:#fff; }}
    .sheet {{ width:auto; max-width:none; margin:0; padding:0; box-shadow:none; border-radius:0; background:#fff; }}
    .key {{ page-break-before:always; break-before:page; border-top:none; padding-top:0; }}
    .question {{ padding:11px 0 12px; }}
    .q-text {{ font-size:14.5px; }}
    .options {{ font-size:14px; gap:5px 16px; }}
    .logo {{ border-radius:9px; }}
  }}
</style>
</head>
<body>
<main class="sheet">
  <header>
    <div class="logo">67</div>
    <div>
      <p class="brand">67函数 · 教师教学工具</p>
      <h1>{esc(topic_label)} · 随堂练习</h1>
    </div>
  </header>
  <div class="meta">
    <div>班级：<span>&nbsp;</span></div>
    <div>姓名：<span>&nbsp;</span></div>
    <div>日期：<span>&nbsp;</span></div>
    <div>得分：<span>&nbsp;</span></div>
  </div>
  <p class="tip">请把每题最合适选项的字母填在题号后的括号内。本卷共 {len(questions)} 题。</p>
  {"".join(q_blocks)}
  {key_html}
  <footer><span>67函数 · 函数教学台</span><span>{esc(topic_label)} · 共 {len(questions)} 题 · {"含答案与解析" if include_key else "学生练习版"}</span></footer>
</main>
</body>
</html>
"""
