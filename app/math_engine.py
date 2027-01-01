"""函数表达式解析、求值、图像采样与数值分析。

只依赖 Python 标准库；不调用 eval，也不执行用户输入的任何代码。
支持的变量：x；可调参数：a、b、c、d；常量：pi（π）、e。
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple


class ExpressionError(ValueError):
    """面向课堂的表达式错误，消息为中文。"""

    def __init__(self, message: str, position: Optional[int] = None, expression: str = ""):
        super().__init__(message)
        self.message = message
        self.position = position
        self.expression = expression


CONSTANTS = {"pi": math.pi, "π": math.pi, "e": math.e}
PARAMS = ("a", "b", "c", "d")


def _safe_div(x: float, y: float) -> float:
    return x / y


FUNCTIONS: Dict[str, Callable] = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "sinh": math.sinh,
    "cosh": math.cosh,
    "tanh": math.tanh,
    "sqrt": math.sqrt,
    "exp": math.exp,
    "ln": math.log,
    "log": math.log,
    "lg": math.log10,
    "abs": abs,
    "floor": math.floor,
    "ceil": math.ceil,
    "sign": lambda v: (1.0 if v > 0 else (-1.0 if v < 0 else 0.0)),
    "round": lambda v: float(round(v)),
}

FUNCTION_HELP = {
    "sin": "sin(x)", "cos": "cos(x)", "tan": "tan(x)",
    "asin": "asin(x)", "acos": "acos(x)", "atan": "atan(x)",
    "sinh": "sinh(x)", "cosh": "cosh(x)", "tanh": "tanh(x)",
    "sqrt": "sqrt(x)", "exp": "exp(x)", "ln": "ln(x)",
    "log": "log(x)", "lg": "lg(x)", "abs": "abs(x)",
    "floor": "floor(x)", "ceil": "ceil(x)", "sign": "sign(x)", "round": "round(x)",
}

SUPERSCRIPTS = {"0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹", "-": "⁻"}


@dataclass
class Token:
    kind: str
    value: str
    pos: int


_TOKEN_RE = re.compile(
    r"\s*(?:(?P<number>(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)"
    r"|(?P<name>[A-Za-zπ_][A-Za-z0-9_π]*)|(?P<op>[+\-*/^(),]))"
)


def tokenize(text: str) -> List[Token]:
    tokens: List[Token] = []
    pos = 0
    n = len(text)
    while pos < n:
        if text[pos].isspace():
            pos += 1
            continue
        m = _TOKEN_RE.match(text, pos)
        if not m:
            raise ExpressionError(
                "无法识别第 %d 个字符「%s」" % (pos + 1, text[pos]), pos, text
            )
        # 查找实际 token 的起点（跳过前导空白）
        raw = m.group(0)
        start = pos + (len(raw) - len(raw.lstrip()))
        if m.group("number") is not None:
            tokens.append(Token("num", m.group("number"), start))
        elif m.group("name") is not None:
            tokens.append(Token("name", m.group("name"), start))
        else:
            tokens.append(Token("op", m.group("op"), start))
        pos = m.end()
    # 支持全角括号/乘号/除号/减号等常见输入
    return tokens


def normalize_input(text: str) -> str:
    """把教学时常用的全角符号、Unicode 运算符换成解析器认识的形式。"""
    table = {
        "（": "(", "）": ")", "，": ",", "×": "*", "·": "*", "÷": "/",
        "－": "-", "＋": "+", "−": "-", "／": "/", "^": "^", "π": "pi",
        "²": "^2", "³": "^3", "√": "sqrt",
    }
    out = []
    for ch in text:
        out.append(table.get(ch, ch))
    return "".join(out).strip()


class Parser:
    def __init__(self, tokens: Sequence[Token], source: str):
        self.tokens = list(tokens)
        self.source = source
        self.i = 0

    def peek(self) -> Optional[Token]:
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def advance(self) -> Token:
        tok = self.peek()
        if tok is None:
            raise ExpressionError("表达式不完整，请检查是否缺少内容", len(self.source), self.source)
        self.i += 1
        return tok

    def error(self, message: str, tok: Optional[Token] = None):
        pos = tok.pos if tok else (self.peek().pos if self.peek() else len(self.source))
        raise ExpressionError(message, pos, self.source)

    def parse(self):
        if self.peek() is None:
            raise ExpressionError("请输入一个函数表达式，例如 sin(x) 或 x^2 - 1", 0, self.source)
        node = self.parse_expr()
        tok = self.peek()
        if tok is not None:
            self.error("第 %d 个字符附近「%s」多余或位置不对" % (tok.pos + 1, tok.value), tok)
        return node

    def parse_expr(self):
        node = self.parse_term()
        while True:
            tok = self.peek()
            if tok is not None and tok.kind == "op" and tok.value in "+-":
                self.advance()
                right = self.parse_term()
                node = ("bin", tok.value, node, right)
            else:
                break
        return node

    def _starts_primary(self, tok: Optional[Token]) -> bool:
        return tok is not None and (tok.kind in ("num", "name") or (tok.kind == "op" and tok.value == "("))

    def parse_term(self):
        node = self.parse_unary()
        while True:
            tok = self.peek()
            if tok is not None and tok.kind == "op" and tok.value in "*/":
                self.advance()
                right = self.parse_unary()
                node = ("bin", tok.value, node, right)
            elif self._starts_primary(tok):
                # 隐式乘法：2x、3(x+1)、x sin(x)、πx ...
                right = self.parse_unary()
                node = ("bin", "*", node, right)
            else:
                break
        return node

    def parse_unary(self):
        tok = self.peek()
        if tok is not None and tok.kind == "op" and tok.value in "+-":
            self.advance()
            operand = self.parse_unary()
            return ("neg", operand) if tok.value == "-" else operand
        return self.parse_power()

    def parse_power(self):
        base = self.parse_atom()
        tok = self.peek()
        if tok is not None and tok.kind == "op" and tok.value == "^":
            self.advance()
            exponent = self.parse_unary()
            return ("bin", "^", base, exponent)
        return base

    def parse_atom(self):
        tok = self.advance()
        if tok.kind == "num":
            try:
                value = float(tok.value)
            except ValueError:
                self.error("数字「%s」格式不正确" % tok.value, tok)
            return ("num", value)
        if tok.kind == "name":
            name = tok.value
            lowered = name.lower()
            nxt = self.peek()
            if lowered in FUNCTIONS:
                if not (nxt is not None and nxt.kind == "op" and nxt.value == "("):
                    self.error("函数 %s 后面需要加括号，例如 %s" % (lowered, FUNCTION_HELP[lowered]), nxt)
                self.advance()
                arg = self.parse_expr()
                close = self.peek()
                if close is None or close.value != ")":
                    self.error("函数 %s 缺少右括号 )" % lowered, close or tok)
                self.advance()
                return ("call", lowered, arg)
            if lowered == "x":
                return ("var", "x")
            if lowered in PARAMS:
                return ("var", lowered)
            if lowered in ("pi", "e"):
                return ("num", CONSTANTS[lowered])
            if name == "π":
                return ("num", math.pi)
            if name in ("sinπ", "cosπ", "tanπ"):
                # 极少数输入“sinπ”没有括号：拆成函数与 π 并给出更友好的提示
                self.error("函数 %s 后面需要加括号，例如 %s(pi)" % (name[:-1], name[:-1]), tok)
            self.error("不认识「%s」。变量可用 x，参数可用 a、b、c、d" % name, tok)
        if tok.kind == "op" and tok.value == "(":
            node = self.parse_expr()
            close = self.peek()
            if close is None or close.value != ")":
                self.error("缺少右括号 )", close or tok)
            self.advance()
            return node
        self.error("这里应该是一个数字、x、参数或括号，却遇到了「%s」" % tok.value, tok)


def parse_expression(text: str):
    """解析表达式，返回 (ast, 规范化后的源文本)。出错时抛出 ExpressionError。"""
    normalized = normalize_input(str(text))
    if not normalized:
        raise ExpressionError("请输入一个函数表达式，例如 sin(x) 或 x^2 - 1", 0, "")
    if len(normalized) > 240:
        raise ExpressionError("表达式有点长，请把它精简到 240 个字符以内", None, normalized)
    depth = 0
    for ch in normalized:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                raise ExpressionError("右括号 ) 比左括号多，请检查括号是否配对", None, normalized)
    if depth != 0:
        raise ExpressionError("左括号比右括号多，请补全右括号 )", None, normalized)
    try:
        tokens = tokenize(normalized)
        tree = Parser(tokens, normalized).parse()
    except ExpressionError:
        raise
    except RecursionError:
        raise ExpressionError("表达式嵌套太深，请稍微简化", None, normalized)
    return tree, normalized


def _eval(node, env: Dict[str, float]) -> float:
    kind = node[0]
    if kind == "num":
        return node[1]
    if kind == "var":
        return env[node[1]]
    if kind == "neg":
        return -_eval(node[1], env)
    if kind == "bin":
        op = node[1]
        left = _eval(node[2], env)
        right = _eval(node[3], env)
        if op == "+":
            return left + right
        if op == "-":
            return left - right
        if op == "*":
            return left * right
        if op == "/":
            return left / right
        if op == "^":
            return left ** right
    if kind == "call":
        return FUNCTIONS[node[1]](_eval(node[2], env))
    raise ExpressionError("表达式结构异常", None, "")


@lru_cache(maxsize=256)
def _compiled_evaluator(node):
    """把只读 AST 编译成闭包；坐标采样每帧会调用上万次。

    与 ``_eval`` 使用完全相同的运算顺序（包括幂运算和函数调用），只是
    把逐节点分派和临时环境字典换成位置参数元组，语义不变。
    """
    kind = node[0]
    if kind == "num":
        value = float(node[1])
        return lambda env: value
    if kind == "var":
        name = node[1]
        if name == "x":
            return lambda env: env[0]
        index = {"a": 1, "b": 2, "c": 3, "d": 4}.get(name)
        if index is not None:
            return lambda env: env[index]
        raise ExpressionError("表达式结构异常", None, "")
    if kind == "neg":
        operand = _compiled_evaluator(node[1])
        return lambda env: -operand(env)
    if kind == "bin":
        op = node[1]
        left = _compiled_evaluator(node[2])
        right = _compiled_evaluator(node[3])
        if op == "+":
            return lambda env: left(env) + right(env)
        if op == "-":
            return lambda env: left(env) - right(env)
        if op == "*":
            return lambda env: left(env) * right(env)
        if op == "/":
            return lambda env: left(env) / right(env)
        if op == "^":
            return lambda env: left(env) ** right(env)
        raise ExpressionError("表达式结构异常", None, "")
    if kind == "call":
        fn = FUNCTIONS[node[1]]
        arg = _compiled_evaluator(node[2])
        return lambda env: fn(arg(env))
    raise ExpressionError("表达式结构异常", None, "")


def evaluate(tree, x: float, params: Optional[Dict[str, float]] = None) -> Optional[float]:
    """在 x 处求值。无定义（如 sqrt(-1)、1/0、ln(0)）或溢出时返回 None。"""
    if params:
        env = (
            float(x), float(params.get("a", 1.0)), float(params.get("b", 1.0)),
            float(params.get("c", 1.0)), float(params.get("d", 1.0)),
        )
    else:
        env = (float(x), 1.0, 1.0, 1.0, 1.0)
    try:
        value = _compiled_evaluator(tree)(env)
        value = float(value)
        if not math.isfinite(value):
            return None
        return value
    except (ValueError, ZeroDivisionError, OverflowError, TypeError, FloatingPointError):
        return None


def function_needs(tree) -> List[str]:
    """列出表达式里实际使用的参数，按 a,b,c,d 顺序。"""
    used = set()

    def walk(node):
        if node[0] == "var" and node[1] in PARAMS:
            used.add(node[1])
        elif node[0] == "neg":
            walk(node[1])
        elif node[0] == "bin":
            walk(node[2]); walk(node[3])
        elif node[0] == "call":
            walk(node[2])

    walk(tree)
    return [p for p in PARAMS if p in used]


def uses_variable_x(tree) -> bool:
    found = False

    def walk(node):
        nonlocal found
        if node[0] == "var" and node[1] == "x":
            found = True
        elif node[0] == "neg":
            walk(node[1])
        elif node[0] == "bin":
            walk(node[2]); walk(node[3])
        elif node[0] == "call":
            walk(node[2])

    walk(tree)
    return found


def _num(value: float, digits: int = 3) -> str:
    if value is None:
        return "—"
    if abs(value) < 1e-10:
        return "0"
    text = ("{:.%df}" % digits).format(value)
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("-0", ""):
        return "0"
    return text


def _prec(op: str) -> int:
    return {"+": 1, "-": 1, "*": 2, "/": 2, "^": 4}.get(op, 5)


def pretty_expression(tree) -> str:
    """把语法树格式化为适合投影显示的数学记号，例如 a·sin(bx + c) + d。"""

    def fmt(node, parent_prec: int = 0, side: str = "") -> str:
        kind = node[0]
        if kind == "num":
            val = node[1]
            if abs(val - math.pi) < 1e-12:
                return "π"
            if abs(val - math.e) < 1e-12:
                return "e"
            return _num(val, 4)
        if kind == "var":
            return node[1]
        if kind == "neg":
            inner = fmt(node[1], 3)
            text = "-" + inner
            return "(" + text + ")" if parent_prec > 3 else text
        if kind == "call":
            return "%s(%s)" % (node[1], fmt(node[2], 0))
        if kind == "bin":
            op = node[1]
            prec = _prec(op)
            if op == "^":
                left = fmt(node[2], prec + 1, "left")
                exponent = node[3]
                if exponent[0] == "num" and float(exponent[1]).is_integer() and 0 <= exponent[1] <= 9:
                    right = "".join(SUPERSCRIPTS[ch] for ch in str(int(exponent[1])))
                elif exponent[0] == "neg" and exponent[1][0] == "num" and float(exponent[1][1]).is_integer() and 0 < exponent[1][1] <= 9:
                    right = "⁻" + "".join(SUPERSCRIPTS[ch] for ch in str(int(exponent[1][1])))
                else:
                    right = fmt(exponent, prec, "right")
                    if exponent[0] == "bin" and _prec(exponent[1]) < prec:
                        right = "(" + right + ")"
                text = left + right
                return "(" + text + ")" if prec < parent_prec else text
            left = fmt(node[2], prec + (1 if side == "right" and op in "-/" else 0), "left")
            right = fmt(node[3], prec + (1 if op in "-/" else 0), "right")
            if op == "*":
                text = left + "·" + right
            elif op == "/":
                text = left + " / " + right
            elif op == "+":
                text = left + " + " + right
            else:
                text = left + " − " + right
            if prec < parent_prec or (prec == parent_prec and side == "right" and op in "+-"):
                return "(" + text + ")"
            return text
        return ""

    return fmt(tree)


def format_number(value: Optional[float], digits: int = 3) -> str:
    return _num(value, digits)


def sample_values(tree, params: Dict[str, float], xmin: float, xmax: float, count: int = 1000):
    xs, ys = [], []
    if xmax <= xmin or count < 2:
        return xs, ys
    step = (xmax - xmin) / (count - 1)
    for i in range(count):
        x = xmin + i * step
        xs.append(x)
        ys.append(evaluate(tree, x, params))
    return xs, ys


_PLOT_Y_LIMIT = 1.0e7
_BOUNDARY_STEPS = 38
_CROSSING_STEPS = 18


def _plot_value(tree, params: Dict[str, float], x: float) -> Optional[float]:
    """采样用的有限值；过大的数值已远超任何教学观察窗口，不参与连线。"""
    y = evaluate(tree, x, params)
    if y is None or not math.isfinite(y) or abs(y) > _PLOT_Y_LIMIT:
        return None
    return y


def _interior_peak_is_discontinuous(tree, params, x0, x1, y0, y1, probes) -> bool:
    """区分宽阔的有限“山峰”和夹在两个采样点之间的偶次极点。

    例如 1/(x−1)² 在两侧同为正，变号检测不会触发；如果极点恰好靠近网格
    一端，单看“内部最大值是否远大于端点”也可能漏判。这里先找内部最大
    样本，再围绕它不断缩小区间：有限极值的最大值会收敛；真正的极点则
    在缩小时持续增大，直至超出绘图上限或数值溢出。
    """
    edge_max = max(abs(y0), abs(y1), 1e-9)
    edge_min = max(min(abs(y0), abs(y1)), 1e-9)
    idx = max(range(len(probes)), key=lambda i: abs(probes[i][1]))
    peak_x, peak_y = probes[idx]
    peak = abs(peak_y)
    # 采样点可能恰好离极点很近：此时一侧端点本身就非常大，内部峰值
    # 反而未必超过它；所以还需与较小的端点比较，再交给放大确认。
    if peak <= 1.0 or (peak <= 4.0 * edge_max and peak <= 16.0 * edge_min):
        return False
    # 初始探针均匀落在 1/8…7/8 处，相邻探针间距为区间宽度的 1/8。
    # 以最大点为圆心、八分之一区间为半径，极值点或极点一定还在这个邻域。
    radius = (x1 - x0) / 8.0
    initial_peak = peak
    for _ in range(18):
        candidates = [peak_x]
        if peak_x - radius >= x0:
            candidates.append(peak_x - radius)
        if peak_x + radius <= x1:
            candidates.append(peak_x + radius)
        best_x, best_y, best = peak_x, peak_y, peak
        for cx in candidates[1:]:
            cy = _plot_value(tree, params, cx)
            if cy is None:
                return True
            if abs(cy) > best:
                best_x, best_y, best = cx, cy, abs(cy)
        if best > max(1.0e6, initial_peak * 20.0):
            return True
        peak_x, peak_y, peak = best_x, best_y, best
        radius *= 0.25
    return False


def _is_discontinuous_crossing(tree, params, x0, y0, x1, y1, steps: int = _CROSSING_STEPS) -> bool:
    """判断一次变号是否真的跨过了零点，还是在渐近线/跳跃间断处“穿过”。

    连续函数在足够小的邻域内，两端的绝对值会一起趋近于 0；而 1/x、tan(x)
    之类的奇点在缩小区间时，两端绝对值反而保持很大（甚至发散）。用二分
    局部化变号区间即可把两者可靠地区分开，不再依赖整幅图的纵向跨度。
    """
    if not (y0 * y1 < 0):
        return False
    original = max(abs(y0), abs(y1))
    if original < 1e-12:
        return False
    lx, lv, rx, rv = x0, y0, x1, y1
    for _ in range(steps):
        mx = (lx + rx) * 0.5
        if mx == lx or mx == rx:
            break
        mv = _plot_value(tree, params, mx)
        if mv is None:
            return True
        if abs(mv) < 1e-14:
            return False
        if (mv < 0) == (lv < 0):
            lx, lv = mx, mv
        else:
            rx, rv = mx, mv
    # 正常的零点穿越，量级会缩小 2^18 倍；跳跃/极点则不会。
    return max(abs(lv), abs(rv)) > max(1e-8, original * 0.01)


def _interval_breaks(tree, params, x0, y0, x1, y1, y_mid) -> bool:
    """相邻采样点之间是否含有竖直渐近线或不连续点。"""
    ym = y_mid
    if ym is None:
        return True
    if y0 * ym < 0 and _is_discontinuous_crossing(tree, params, x0, y0, (x0 + x1) * 0.5, ym):
        return True
    if ym * y1 < 0 and _is_discontinuous_crossing(tree, params, (x0 + x1) * 0.5, ym, x1, y1):
        return True
    # 偶次极点（例如 1/x²）两侧不变号，也不一定有符号变化。补充八等分
    # 探针覆盖可能的峰，再用局部放大确认它是否为真正的发散。
    probes = [((x0 + x1) * 0.5, ym)]
    for i in (1, 2, 3, 5, 6, 7):
        px = x0 + (x1 - x0) * i / 8.0
        py = _plot_value(tree, params, px)
        if py is None:
            return True
        probes.append((px, py))
    return _interior_peak_is_discontinuous(tree, params, x0, x1, y0, y1, probes)


def _boundary_run(tree, params, good_x, good_y, bad_x) -> List[Tuple[float, float]]:
    """从定义域内的点二分逼近边界；保留沿途点，让曲线真正画到边界/坐标轴。"""
    pts = [(good_x, good_y)]
    good, bad, gy = good_x, bad_x, good_y
    for _ in range(_BOUNDARY_STEPS):
        mid = (good + bad) * 0.5
        if mid == good or mid == bad:
            break
        my = _plot_value(tree, params, mid)
        if my is None:
            bad = mid
        else:
            good, gy = mid, my
            pts.append((mid, my))
    return pts


@lru_cache(maxsize=256)
def _is_globally_continuous(tree) -> bool:
    """表达式在整个实数范围内有限且连续时返回 True（保守判定）。

    这类函数不会藏有竖直渐近线、偶次极点或定义域边界，采样点之间无需
    做变号二分与七点探针。只做结构判定，不依赖参数的具体值，因此拖动
    滑块时仍然成立。除法、tan、开方、对数、负数/未知指数、取整等一律
    返回 False，继续走原有的精确断段探测。
    """
    kind = tree[0]
    if kind in ("num", "var"):
        return True
    if kind == "neg":
        return _is_globally_continuous(tree[1])
    if kind == "call":
        return tree[1] in ("sin", "cos", "atan", "sinh", "cosh", "tanh", "exp", "abs") \
            and _is_globally_continuous(tree[2])
    if kind == "bin":
        op = tree[1]
        left, right = tree[2], tree[3]
        if op in ("+", "-", "*"):
            return _is_globally_continuous(left) and _is_globally_continuous(right)
        if op == "^" and _is_globally_continuous(left) and _is_globally_continuous(right):
            # x 的非负整数次幂是整函数；正数常数的任意实指数幂也在 R 上光滑。
            if right[0] == "num":
                exponent = float(right[1])
                if math.isfinite(exponent) and exponent >= 0 and exponent == int(exponent):
                    return True
            if left[0] == "num" and float(left[1]) > 0:
                return True
        return False
    return False


def build_segments(tree, params: Dict[str, float], xmin: float, xmax: float, count: int = 1200):
    """生成连续可画的曲线段。

    在竖直渐近线、定义域边界处精确断开；后者向边界二分补点，避免
    x^0.5、sqrt(x)、log(x) 等曲线在靠近坐标轴时提前“消失”。返回的
    每一段内部都是连续的，渲染器可放心按折线绘制并裁剪到绘图区。
    """
    xs, ys = sample_values(tree, params, xmin, xmax, count)
    if not xs:
        return []
    # 统一把无定义、无穷大和远超窗口的值视作“此处无曲线”。
    ys = [None if (y is None or not math.isfinite(y) or abs(y) > _PLOT_Y_LIMIT) else y for y in ys]
    if _is_globally_continuous(tree):
        # 整函数/多项式/三角函数等没有隐藏的竖直间断，采样点直接连线。
        # 若数值超出绘图上限而被过滤，就在那里自然断开，由渲染裁剪。
        simple: List[List[Tuple[float, float]]] = []
        run: List[Tuple[float, float]] = []
        for x, y in zip(xs, ys):
            if y is None:
                if len(run) > 1:
                    simple.append(run)
                run = []
            else:
                run.append((x, y))
        if len(run) > 1:
            simple.append(run)
        return simple
    segments: List[List[Tuple[float, float]]] = []
    current: List[Tuple[float, float]] = []

    def finish():
        nonlocal current
        if len(current) > 1:
            segments.append(current)
        current = []

    def append_point(x, y):
        if current and current[-1][0] == x and current[-1][1] == y:
            return
        current.append((x, y))

    for i in range(len(xs)):
        x, y = xs[i], ys[i]
        if i == 0:
            if y is not None:
                current = [(x, y)]
            continue
        px, py = xs[i - 1], ys[i - 1]
        if py is None and y is None:
            continue
        if py is None and y is not None:
            # 从无定义进入定义域：从边界向右侧（绘制方向）补点。
            finish()
            run = _boundary_run(tree, params, x, y, px)
            current = list(reversed(run))
            continue
        if py is not None and y is None:
            # 从定义域走向边界/空洞：补到边界后结束这一段。
            if not current:
                current = [(px, py)]
            run = _boundary_run(tree, params, px, py, x)
            for bx, by in run[1:]:
                append_point(bx, by)
            finish()
            continue
        # 两端都有定义，先判断中间是否存在真正的断裂。
        mx = (px + x) * 0.5
        my = _plot_value(tree, params, mx)
        if _interval_breaks(tree, params, px, py, x, y, my):
            if my is None:
                # 定义域空洞或恰好拍到奇点：两侧各自收敛到边界，不跨接。
                if not current:
                    current = [(px, py)]
                for bx, by in _boundary_run(tree, params, px, py, mx)[1:]:
                    append_point(bx, by)
                finish()
                run = _boundary_run(tree, params, x, y, mx)
                current = list(reversed(run))
            else:
                # 普通间断/渐近线：各有限采样点属于各自分支，直接断开。
                finish()
                current = [(x, y)]
            continue
        if not current:
            current = [(px, py)]
        append_point(x, y)
    finish()
    return segments


def _bisect_zero(tree, params, left, right, fl, fr):
    for _ in range(48):
        mid = (left + right) / 2.0
        fm = evaluate(tree, mid, params)
        if fm is None:
            return mid
        if abs(fm) < 1e-11:
            return mid
        if (fl < 0) == (fm < 0):
            left, fl = mid, fm
        else:
            right, fr = mid, fm
    return (left + right) / 2.0


def _golden_extreme(tree, params, left, right, maximize=True, iterations=36):
    phi = (math.sqrt(5) - 1) / 2
    a, b = left, right
    c = b - phi * (b - a)
    d = a + phi * (b - a)
    fc, fd = evaluate(tree, c, params), evaluate(tree, d, params)
    if fc is None or fd is None:
        return None
    for _ in range(iterations):
        if (fc > fd) == maximize:
            b, d, fd = d, c, fc
            c = b - phi * (b - a)
            fc = evaluate(tree, c, params)
            if fc is None:
                return None
        else:
            a, c, fc = c, d, fd
            d = a + phi * (b - a)
            fd = evaluate(tree, d, params)
            if fd is None:
                return None
    x = (a + b) / 2.0
    y = evaluate(tree, x, params)
    return (x, y) if y is not None else None


@dataclass
class Analysis:
    zeros: List[float] = field(default_factory=list)
    y_intercept: Optional[float] = None
    extrema: List[dict] = field(default_factory=list)
    parity: str = "无法判断"
    parity_note: str = ""
    sampled: bool = True


def analyze_function(tree, params: Dict[str, float], xmin: float, xmax: float, sample_count: int = 1200) -> Analysis:
    """在当前视野内做数值观察：零点、y 轴交点、局部极值、奇偶性。"""
    result = Analysis()
    if xmax <= xmin:
        return result
    xs, ys = sample_values(tree, params, xmin, xmax, sample_count)
    finite_ys = [y for y in ys if y is not None]

    # y 轴截距
    y0 = evaluate(tree, 0.0, params)
    result.y_intercept = y0

    # 零点
    zeros: List[float] = []
    # 原点也可能是零点（例如 sqrt(x)、x^0.5、x^2）。采样网格不一定恰好
    # 落在 0 上，且定义域边界开始的有限点会跳过符号变化判断，因此单独检查。
    if xmin <= 0.0 <= xmax and result.y_intercept is not None and abs(result.y_intercept) < 1e-9:
        zeros.append(0.0)
    # 同时保留首尾有限采样点本身恰为零的情形（例如自定义端点）。
    finite_indices = [i for i, value in enumerate(ys) if value is not None]
    if finite_indices:
        for edge in (finite_indices[0], finite_indices[-1]):
            if abs(ys[edge]) < 1e-9:
                zeros.append(xs[edge])
    for i in range(1, len(xs)):
        y1, y2 = ys[i - 1], ys[i]
        if y1 is None or y2 is None:
            continue
        if abs(y2) < 1e-9:
            zeros.append(xs[i])
        elif y1 * y2 < 0:
            # 排除渐近线：符号变化处至少一侧数值应比较小，或附近有中间值
            if min(abs(y1), abs(y2)) > 60:
                mid = evaluate(tree, (xs[i - 1] + xs[i]) / 2.0, params)
                if mid is None or abs(mid) > 5:
                    continue
            root = _bisect_zero(tree, params, xs[i - 1], xs[i], y1, y2)
            zeros.append(root)
    dedup: List[float] = []
    for z in sorted(zeros):
        if not dedup or abs(z - dedup[-1]) > max(1e-3, (xmax - xmin) * 1e-4):
            # 排除渐近线误报：根附近函数值应该接近 0
            fz = evaluate(tree, z, params)
            if fz is not None and abs(fz) < 1.0:
                dedup.append(z)
    result.zeros = dedup[:24]

    # 局部极值
    extrema: List[dict] = []
    for i in range(1, len(xs) - 1):
        ym, yc, yp = ys[i - 1], ys[i], ys[i + 1]
        if ym is None or yc is None or yp is None:
            continue
        if yc > ym and yc > yp:
            kind, maximize = "极大值", True
        elif yc < ym and yc < yp:
            kind, maximize = "极小值", False
        else:
            continue
        found = _golden_extreme(tree, params, xs[i - 1], xs[i + 1], maximize)
        if found is None:
            continue
        x, y = found
        # 过滤掉间断点附近由数值抖动造成的伪极值
        if abs(y) > 1e6:
            continue
        if any(abs(x - e["x"]) < max(1e-3, (xmax - xmin) * 1e-4) for e in extrema):
            continue
        extrema.append({"kind": kind, "x": x, "y": y})
    result.extrema = extrema[:12]

    # 奇偶性：在对称点取样比较
    samples = [0.63, 1.07, 1.61, 2.23, 0.91, 1.37]
    even_ok = True
    odd_ok = True
    compared = 0
    for t in samples:
        if t > max(abs(xmin), abs(xmax)):
            continue
        fp = evaluate(tree, t, params)
        fm = evaluate(tree, -t, params)
        if fp is None or fm is None:
            even_ok = False
            odd_ok = False
            continue
        compared += 1
        scale = max(1.0, abs(fp), abs(fm))
        if abs(fp - fm) > 1e-6 * scale:
            even_ok = False
        if abs(fp + fm) > 1e-6 * scale:
            odd_ok = False
    if compared == 0:
        result.parity = "无法判断"
        result.parity_note = "当前点附近无定义"
    elif even_ok:
        result.parity = "偶函数"
        result.parity_note = "图像关于 y 轴对称"
    elif odd_ok:
        result.parity = "奇函数"
        result.parity_note = "图像关于原点对称"
    else:
        result.parity = "非奇非偶"
        result.parity_note = "取对称点比较，二者均不恒等"
    return result


def safe_eval_expression(text: str, x: float, params: Dict[str, float]):
    tree, _ = parse_expression(text)
    return evaluate(tree, x, params)
