"""无需图形界面的核心回归测试。

运行：
    python -m unittest discover -s tests -v

测试只依赖标准库和应用自身的纯 Python 模块，不需要安装 Qt。
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.curriculum import TOPICS, build_quiz_html, generate_quiz  # noqa: E402
from app.math_engine import (  # noqa: E402
    ExpressionError,
    analyze_function,
    build_segments,
    evaluate,
    function_needs,
    parse_expression,
)


def tree_of(source: str):
    return parse_expression(source)[0]


class MathEngineTests(unittest.TestCase):
    def test_basic_evaluation_and_implicit_multiplication(self):
        self.assertAlmostEqual(evaluate(tree_of("2x+1"), 3), 7.0)
        self.assertAlmostEqual(evaluate(tree_of("x^2 - 1"), 2), 3.0, places=12)
        self.assertAlmostEqual(evaluate(tree_of("sin(x)^2 + cos(x)^2"), 1.234), 1.0, places=10)
        self.assertIsNone(evaluate(tree_of("1/x"), 0))
        self.assertIsNone(evaluate(tree_of("sqrt(x)"), -1))

    def test_parameters_are_detected_and_applied(self):
        tree = tree_of("a*sin(b*x+c)+d")
        self.assertEqual(function_needs(tree), ["a", "b", "c", "d"])
        params = {"a": 1.5, "b": 1.0, "c": 0.0, "d": 0.5}
        self.assertAlmostEqual(evaluate(tree, 0, params), 0.5)
        self.assertAlmostEqual(evaluate(tree, 1.5707963267948966, params), 2.0)

    def test_domain_boundary_is_connected_to_origin(self):
        # Aurora 2.1.0 的回归点：x^0.5 / sqrt(x) 必须接到原点，而不是留缝。
        tree = tree_of("x^0.5")
        segs = build_segments(tree, {}, -3.76, 5.1, 1200)
        self.assertEqual(len(segs), 1)
        self.assertAlmostEqual(segs[0][0][0], 0.0, places=9)
        # 0^0.5 的浮点结果可能是极小的非零数，误差应远小于一个像素。
        self.assertAlmostEqual(segs[0][0][1], 0.0, places=6)
        self.assertGreater(segs[0][-1][1], 2.0)

    def test_discontinuity_is_not_bridged(self):
        # 真正的间断点不能被连成一条竖线。
        segs = build_segments(tree_of("1/x"), {}, -8.5, 8.5, 1200)
        self.assertEqual(len(segs), 2)
        left, right = segs
        self.assertLess(left[-1][0], 1e-4)
        self.assertGreaterEqual(right[0][0], 0.0)
        self.assertGreater(right[1][1], 1e5)
        self.assertLess(left[-1][1], -1e5)

    def test_analysis_reports_origin_zero(self):
        analysis = analyze_function(tree_of("sqrt(x)"), {}, -3.76, 5.1, 1200)
        self.assertTrue(analysis.zeros)
        self.assertAlmostEqual(analysis.zeros[0], 0.0, places=6)
        self.assertEqual(analysis.y_intercept, 0.0)

    def test_invalid_expression_has_readable_error(self):
        with self.assertRaises(ExpressionError) as caught:
            parse_expression("sin(")
        self.assertTrue(str(caught.exception))


class CurriculumTests(unittest.TestCase):
    def test_four_topics_are_available(self):
        self.assertEqual(
            [topic["id"] for topic in TOPICS],
            ["quadratic", "trig", "explog", "concept"],
        )

    def test_quiz_is_deterministic_and_well_formed(self):
        for topic in TOPICS:
            with self.subTest(topic=topic["id"]):
                qs = generate_quiz(topic["id"], 8, 20261231)
                self.assertEqual(len(qs), 8)
                self.assertEqual(len({q["prompt"] for q in qs}), 8)
                for q in qs:
                    # 题型以四选一为主，部分比较题/读数题有 4–5 个选项。
                    self.assertTrue(4 <= len(q["options"]) <= 5)
                    self.assertIn(q["answer"], range(len(q["options"])))
                    self.assertEqual(len(set(q["options"])), len(q["options"]))
                    self.assertTrue(q["explanation"])
                again = generate_quiz(topic["id"], 8, 20261231)
                self.assertEqual(qs, again)

    def test_teacher_html_has_answers_and_student_html_does_not(self):
        questions = generate_quiz("quadratic", 5, 42)
        teacher = build_quiz_html("二次函数", questions, include_key=True)
        student = build_quiz_html("二次函数", questions, include_key=False)
        self.assertIn("参考答案", teacher)
        self.assertNotIn("参考答案", student)
        self.assertIn("<!DOCTYPE html>", student)
        self.assertIn("二次函数", student)
        self.assertEqual(student.count('class="question'), 5)


if __name__ == "__main__":
    unittest.main()
