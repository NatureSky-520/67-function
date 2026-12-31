# 参与 67函数 的开发

感谢你愿意改进这个面向数学教师的教学工具。提交 Issue 或 Pull Request 前，请先阅读下面的约定。

## 环境准备

1. 使用 Windows 10 / 11 64 位、Python 3.9+（开发版本使用 Python 3.12.9）。
2. Fork 本仓库并创建自己的工作分支，例如 `feature/focus-mode-shortcuts` 或 `fix/plot-boundary`。
3. 安装并运行：

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   python run_67.py
   ```

4. 修改界面后请至少在 1440×900、1100×650、900×590 三个窗口尺寸下检查；Windows 高 DPI 下也建议查看 125% / 150% 缩放。

## 提交前检查

```powershell
# 核心逻辑回归（无需图形界面）
python -m unittest discover -s tests -v

# 语法检查
python -m compileall -q app run_67.py tests tools
```

涉及绘图、题库或交互的修改，请在 PR 描述中说明验证过的公式、尺寸或操作路径；如果改变了界面，请更新 `docs/screenshots/` 中对应截图（只放软件界面，不要放入个人桌面、班级名单或无关窗口）。

## 代码约定

- 使用 Python 3.9+ 语法，源码文件带 `from __future__ import annotations`。
- 保持 `app/math_engine.py`、`app/curriculum.py` 仅依赖标准库；新增第三方依赖须先讨论，并同步更新 `requirements*.txt` 和 `THIRD_PARTY_NOTICES.md`。
- 界面颜色、字体、间距优先复用 `app/qt_theme.py` 的设计令牌，不在业务控件中散落硬编码色值。
- 解析器、绘图和数值分析修改必须有可重复的测试；新增题型的选项数量、正确答案下标和解析必须自洽。
- 请在提交前删除 `__pycache__`、构建产物和本地生成的试卷 / JSON；它们已经在 `.gitignore` 中忽略。
- 提交信息建议使用清晰的动词短语，例如 `fix: 将 sqrt(x) 曲线接到原点`、`docs: 补充高 DPI 验证说明`。

## 提交内容边界

本仓库只接受 **67函数软件** 相关的代码、图标、软件界面截图和文档。请不要提交：

- 宣传片、视频工程、成片、配乐、海报或其他音视频素材；
- 你无权再分发的字体、图片、题目或商业素材；
- 真实学生姓名、班级名册、成绩、本机绝对路径、访问令牌或任何密钥。

提交 Pull Request 即表示你同意以本仓库的 MIT License 提供你的贡献，并确认贡献内容不侵犯第三方权利。

## 报告问题

Issue 中请写明：系统版本、Python 与 PySide6 版本、窗口尺寸 / 缩放比例、操作步骤、实际结果与期望结果。涉及公式时可同时给出表达式和当前观察窗口。涉及界面显示时附上不含隐私的截图会很有帮助。

我们不承诺固定响应时间；维护者会尽量在可复现的前提下处理问题。
