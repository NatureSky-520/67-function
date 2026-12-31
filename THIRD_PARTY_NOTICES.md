# 第三方组件与许可提示

67函数 的应用逻辑、界面代码、原创图标与教学题库内容以本仓库的 MIT License 发布。以下第三方组件不被 MIT License 覆盖，而是分别遵循其自身许可。本文件是说明性提示，不构成法律意见；分发二进制前请阅读各项目的正式许可文本。

## 运行时依赖

| 组件 | 开发与验证版本 | 许可信息 | 说明 |
| --- | --- | --- | --- |
| Qt for Python · **PySide6-Essentials** | 6.12.0 | LGPLv3-only / GPLv2-only / GPLv3-only，或 Qt 商业许可（多许可） | 官方轮子自带 Qt 运行库；通过 `pip install -r requirements.txt` 安装，不包含在本仓库中。项目主页：<https://pyside.org> ；许可说明：<https://www.qt.io/licensing/> |
| **shiboken6** | 6.12.0 | 与 PySide6 相同的多许可选项 | 由 PySide6-Essentials 自动安装的 Python 绑定生成器运行库。 |
| Python 标准库 | 3.9+（验证 3.12.9） | PSF License | 随用户的 Python 解释器提供。 |

### 分发含 Qt 的可执行文件时

若你使用 PyInstaller 等工具打包并分发 `67函数.exe`，其中会包含 Qt 库。以 LGPLv3 方式使用时，常见要求包括：随分发提供相应许可证文本与版权声明、标明使用了 Qt、保留用户替换或重新链接 Qt 库的可行途径，以及不限制用户为调试修改而反向工程的权利。请根据你自己的分发方式核对 Qt 的 LGPL 合规指南；如不希望承担这些义务，可考虑 Qt 商业许可。本仓库不代替你作出许可选择。

## 仅构建或开发时使用的工具

| 组件 | 验证版本 | 许可信息 | 用途 |
| --- | --- | --- | --- |
| **PyInstaller** | 6.22.3 | GPLv2-or-later，附有允许打包非自由程序的分发例外 | 把本软件打成单文件；不安装也可以直接运行源码。许可：<https://pyinstaller.org/en/stable/license.html> |
| **Pillow** | 13.0.0 | MIT-CMU | 仅在重新运行 `tools/make_icon.py` 生成图标时需要。项目主页：<https://python-pillow.org/> |

## 字体、图标与素材

- 应用不捆绑字体文件，文字优先使用 Windows 等系统自带的 Microsoft YaHei UI / Microsoft YaHei、Cambria Math、Bahnschrift、Segoe UI 等；这些字体的许可由系统提供方决定，不随本仓库分发。
- `assets/` 内的 67 函数图标由 `tools/make_icon.py` 以几何图形与文字原创绘制，属于本仓库 MIT 许可的内容。
- `docs/screenshots/` 是软件自身的运行截图；截图里显示的系统字体不构成字体的再分发。
- 本仓库不包含任何宣传片、视频工程、配乐、成片、海报或第三方教学图片。示例图库用公式与文字自绘，不依赖外部图片或在线资源。

如你发现遗漏的第三方权利，请通过仓库 Issue 联系维护者补充说明。
