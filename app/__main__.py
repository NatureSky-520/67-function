"""支持在项目目录中 `python -m app` 启动。"""

from .qt_application import main


if __name__ == "__main__":
    raise SystemExit(main())
