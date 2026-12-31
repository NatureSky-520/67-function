"""67函数 Aurora —— 应用入口（源码运行与单文件 exe 共用）。

在项目根目录运行：python run_67.py
运行时只需要 PySide6（Qt for Python），不需要联网，也不依赖 Tkinter。
"""
from __future__ import annotations

import sys
from pathlib import Path


def _prepare_path() -> None:
    # 源码运行时从项目目录导入 app；PyInstaller 冻结后从解包目录导入。
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    if str(base) not in sys.path:
        sys.path.insert(0, str(base))


def main() -> int:
    _prepare_path()
    try:
        from app.qt_application import main as run_app
    except ImportError as exc:
        # 极端情况下 Qt 组件不完整：用标准库给出可读的错误，不把异常直接闪退。
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(
                None,
                "67函数 启动失败：Qt 组件未能载入。\n\n"
                "请从源代码运行 `pip install -r requirements.txt`，"
                "或重新获取完整的单文件程序。\n\n" + str(exc),
                "67函数 · 启动失败", 0x10,
            )
        except Exception:
            print("67函数 启动失败：", exc, file=sys.stderr)
        return 1
    return int(run_app() or 0)


if __name__ == "__main__":
    raise SystemExit(main())

