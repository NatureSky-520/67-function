# 67函数 · Aurora

<p align="center"><img src="assets/icon.png" width="112" alt="67函数图标：深蓝坐标网格上的 67 与珊瑚橙抛物线"></p>

<p align="center"><strong>让每一个函数，都被看见。</strong></p>

<p align="center">面向数学教师的离线函数教学工作台 · <strong>v2.2.1 Aurora</strong></p>

> 一个基于 **Python + PySide6 / Qt 6** 的教师端教学软件：多函数绘图、参数实验、教师教案、随堂练习和专注计时器集中在同一个窗口。实时函数图像支持 **OpenGL GPU 硬件加速**，也可一键切换 CPU 兼容渲染。数据只保存在本机，不联网、不需要账号。

![67函数 Aurora 教学工作台](docs/screenshots/01-home.png)

## 这个仓库包含什么

本仓库 **只包含「67函数」软件本身**：源代码、原创程序图标、软件界面截图、打包配置、测试和开源文档。

不包含宣传片、视频工程、配乐、成片、推广海报或任何音视频素材。运行时不需要这些内容。

- 主程序版本：`2.2.1`（Aurora）
- 验证环境：Windows 11 64 位、Python 3.12.9、PySide6-Essentials 6.12.0
- 运行依赖：仅 `PySide6-Essentials`；表达式解析、数值分析、绘图与题库全部由本仓库代码实现
- 开源许可：MIT（见 [LICENSE](LICENSE)）；第三方依赖许可见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

## 快速开始

建议使用 Windows 10 / 11 64 位和 Python 3.9 及以上版本。以下命令在 PowerShell 中执行：

```powershell
# 进入本仓库目录（目录名是中文「67函数」）
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python run_67.py
```

也可以使用 `python -m app` 启动。首次安装需要联网下载 Qt 依赖；**安装完成后即可断网运行**。如果电脑上有多个 Python，请统一用 `py -3 -m pip ...` 与 `py -3 run_67.py`，让安装和运行指向同一个解释器。旧版 Tkinter 代码不在本仓库中，也不需要安装 Tk。

## 界面

| 函数实验室 · 正弦型 | 函数实验室 · 二次函数 |
| --- | --- |
| ![v2.2.1 函数实验室：GPU 加速与 4× MSAA](docs/screenshots/02-lab.png) | ![二次函数实验](docs/screenshots/03-lab-quadratic.png) |

| 示例图库 · 12 个场景 | 教师教案 |
| --- | --- |
| ![示例图库](docs/screenshots/04-library.png) | ![正弦型函数教案](docs/screenshots/05-lesson.png) |

| 随堂练习 | 专注计时器 |
| --- | --- |
| ![随堂练习](docs/screenshots/06-practice.png) | ![专注计时器](docs/screenshots/07-tools.png) |

更多截图：[关于窗口](docs/screenshots/08-about.png) · [使用指南](docs/screenshots/09-guide.png) · [150% 缩放](docs/screenshots/10-hidpi-150.png) · [1100×650 紧凑窗口](docs/screenshots/11-compact-window.png) · [1920×1150 最大化主图](docs/screenshots/13-lab-maximized.png) · [单独看图](docs/screenshots/14-focus-mode.png) · [坐标轴边界修复示例](docs/screenshots/15-boundary-fixed.png) · [PNG 导出示例](docs/screenshots/16-export-example.png) · [GPU 加速状态](docs/screenshots/19-gpu-acceleration.png) · [CPU 兼容渲染状态](docs/screenshots/20-cpu-fallback.png)

> 上表中除 GPU 状态图外，其余界面图沿用 v2.2.0 的 Aurora 界面；v2.2.1 主要改善绘图热路径、GPU 曲线边缘质量与运行流畅度，不改变信息架构与主要交互。

## v2.2.1 更新：拖动参数更跟手，GPU 曲线边缘更细腻

- **GPU 视口请求 4× MSAA**：在原有 OpenGL 视口上请求四倍多重采样，本机实测曲线边缘比单采样更平滑、更接近 CPU 矢量绘制的观感（最终采样数可由显卡 / 驱动决定）。可用环境变量 `SIXTYSEVEN_GPU_MSAA=0/2/4/8` 调整，默认 `4`；`0` 可关闭。PNG / SVG 导出仍走独立的 CPU 矢量路径，不受此设置影响。
- **绘图热路径加速**：表达式首次解析后编译为可复用的求值器；连续函数的采样、曲线与观察标记使用有界缓存；GPU 视口仅在真实显示并成功绘制后完成健康自检，正常使用时不会周期性计时轮询。数值分析精度与交互行为保持不变。
- **本机实测（RTX 4050 Laptop GPU，1440×900）**：同一正弦函数静置重绘，GPU 中位 **4.43 ms/帧**，CPU 中位 **6.53 ms/帧**（约快 **1.47 倍**）。连续拖动参数 `b` 并重绘，12 个示例场景的 GPU 中位耗时 **5.28–11.26 ms/帧**，CPU 为 **5.14–12.80 ms/帧**；中位加速约 **1.08 倍**（各场景 0.97–1.30 倍，一次函数在测量噪声内相当，并非所有场景都更快）。这些是当前开发机的同步绘制时间，不是所有显卡的帧率承诺；集成显卡仍可手动切到 CPU，自动回退机制保持不变。
- **回归验证**：重新检查 GPU / CPU 对照、切换与重启记忆、环境变量强制 CPU、软件渲染器回退、绘制失败回退、两种后端导出哈希一致；并重新构建、启动、正常退出单文件构建（版本资源 `2.2.1.0`）。采样设置、测量方法与排错见 [`docs/GPU_ACCELERATION.md`](docs/GPU_ACCELERATION.md)。

![v2.2.1 函数实验室：实时图像由 GPU 渲染并请求 4× MSAA，卡片显示 GPU 加速](docs/screenshots/02-lab.png)

![同一函数在关闭 GPU 后由 CPU 兼容路径绘制：图像、标记与交互保持不变，并显示 CPU 渲染状态](docs/screenshots/20-cpu-fallback.png)

## v2.2.0：引入 OpenGL GPU 加速看图

- 函数实验室的实时图像视口在兼容的 Windows 显卡上使用 Qt `QOpenGLWidget` 与 `OpenGL2` 绘制引擎，由显卡完成抗锯齿栅格化与合成。画图卡片标题旁显示 `GPU 加速`（初始化中显示 `GPU 初始化中…`）；其余界面控件仍是轻量 Qt 控件。
- 程序读取实际 OpenGL 厂商、型号、版本，并检查绘制自检；`llvmpipe`、`SwiftShader` 等软件实现不会被当作硬件加速。上下文失败或绘制异常时自动在原窗口回退 `CPU 渲染`，保留当前函数、参数和视窗。
- 菜单「工作台 → GPU 加速看图」可即时切换并记忆；环境变量 `SIXTYSEVEN_RENDER_BACKEND=cpu` 强制 CPU，`gpu` 主动尝试 GPU。标识悬浮提示显示显卡型号、OpenGL 版本或回退原因。
- **PNG / SVG 导出不受影响**：导出继续使用独立的 CPU 矢量路径，同一函数在 GPU 与 CPU 模式下导出的 PNG 哈希完全一致。
- 本开发机实测：NVIDIA GeForce RTX 4050 Laptop GPU，OpenGL 4.6.0 NVIDIA 621.47，实际绘制引擎 `Type.OpenGL2`；GPU/CPU 切换、重启记忆、环境变量、软件渲染器回退、绘制失败回退、交互与导出均通过测试。细节与兼容性说明见 [`docs/GPU_ACCELERATION.md`](docs/GPU_ACCELERATION.md)。

## 功能一览

### 1. 教学工作台

今日问候、日期、常用函数一键直达、四张功能入口卡和一节函数课的建议流程。支持 **保存工作区**（函数表达式、显示状态、参数、视窗和设置保存为 JSON）和 **新建实验**。

### 2. 函数实验室

- 最多四个函数槽 f₁～f₄，独立曲线配色、显示 / 隐藏、移除与切换当前函数。
- 自研表达式解析与绘图，无第三方数学库依赖：支持 `+ - × ÷ ^`、括号、隐式乘法（如 `2x`、`a(x-c)^2`）、常用函数 `sin cos tan asin acos atan sinh cosh tanh exp ln lg abs sqrt floor ceil sign round` 等，以及常量 `pi`、`π` 和 `e`。
- 参数滑块 `a b c d` 及扩展参数按当前表达式显示；提供随函数类型变化的变量含义、提示与默认参数。
- **GPU 看图后端**：默认在嵌入的 OpenGL 视口内由显卡绘制、合成，并请求 4× MSAA；不支持硬件 OpenGL 时自动回退 CPU。菜单「工作台 → GPU 加速看图」或环境变量 `SIXTYSEVEN_RENDER_BACKEND=cpu / gpu` 可选；`SIXTYSEVEN_GPU_MSAA=0/2/4/8` 可调整采样。状态标识显示实际后端。
- **图像交互**：滚轮以指针位置为中心缩放、按住拖动平移、双击或 `Home/0` 复位、`+/-` 缩放；支持单指平移、双指捏合以及触控板手势。GPU 与 CPU 后端下交互和几何一致。
- **图像观察**：在当前视窗内数值估算零点、y 轴交点、局部极值、奇偶性，并明确标注结果来自有限采样，关键结论需结合解析推导。
- **单独看图**：右上角「单独看图」隐藏侧栏、菜单、表达式和参数面板，在同一窗口将当前函数图像放到最大；`Esc` 或「退出看图」恢复，参数与视窗原样保留。
- **图像导出**：当前图可导出为带坐标轴、网格、曲线与标记的 **PNG** 或矢量 **SVG**。导出走独立 CPU 矢量路径，不依赖窗口显卡后端。
- **12 个内置教学场景**与随机出图；非法表达式给出可读提示并保留上一次有效曲线。
- **Aurora 2.1.0 边界修复**：`sqrt(x)`、`ln(x)`、`x^0.5` 等曲线会完整接到定义域边界，同时仍能识别 `1/x`、`1/(x-1)^2`、`tan(x)` 等间断，不把渐近线连起来。窗口显示与 PNG / SVG 导出共用同一套采样裁剪逻辑。

### 3. 示例图库

12 个精选教学场景，按「一次与二次 / 幂与反比例 / 三角函数 / 指对与综合」分类；可按名称、公式、关键词与简介搜索。每个场景可一键送入实验室，或打开配套教师教案。

### 4. 随堂练习

- 四个知识板块，5 / 8 / 10 题，一键换题；同组题目不重复。
- 随堂作答即时反馈：显示对错、高亮正确答案与逐题解析；自动统计已作答、答对、正确率和进度。
- **教师参考答案开关**：当前题可显示教师版解析，或在学生版隐藏。
- **导出可打印 HTML 试卷**：教师版含答案与解析，学生版只含题目；页面自包含、无外部资源，适合 A4 打印。

### 5. 课堂工具 · 专注计时器

预设 1 / 3 / 5 / 10 分钟与 ±1 分钟微调，支持开始、暂停 / 继续、重置、再来一轮。切换页面时计时继续，结束时提示并显示顶部通知；环形进度显示剩余时间。

### 菜单与快捷键

- 菜单栏：文件 / 工作台 / 帮助；侧栏：使用指南、关于。工作台菜单包含可勾选的「GPU 加速看图」。
- `F1` 使用指南，`Esc` 关闭对话框；`Ctrl+1` 至 `Ctrl+5` 切换五个视图；其他导出、新建、保存工作区快捷键见菜单。
- 采用系统字体回退：Microsoft YaHei UI / Microsoft YaHei / PingFang SC / Noto Sans CJK，公式优先 Cambria Math / STIX Two Math / Times New Roman。仓库不分发第三方字体文件。

## 打包 Windows 单文件程序

打包只在需要时进行，普通用户运行源码不需要安装 PyInstaller。

```powershell
python -m pip install -r requirements-build.txt
python -m PyInstaller --noconfirm --clean 67函数.spec
```

生成文件为 `dist\67函数.exe`（单文件、窗口程序、无控制台、内嵌图标与版本信息）。`67函数.spec` 会把 `assets/` 一起打入并排除未使用的 Tkinter 等模块。

- 单文件运行时会先解压内置运行环境，首次启动可能需要数秒。
- 请把程序放在当前用户可正常运行的位置。当前打包配置使用系统临时目录创建并清理 `_MEI*` 解包目录；不要从压缩包预览窗口直接启动。若系统临时目录不可写，请先修复当前用户的 TEMP 权限。
- 未签名的本地构建可能触发 Windows SmartScreen 提示；公开发布时建议签名并校验哈希。
- 重新生成图标（可选）：`python -m pip install "Pillow>=11,<14"` 后运行 `python tools/make_icon.py`。应用运行与打包使用已有 `assets/` 文件，不需要 Pillow。

## 测试

```powershell
python -m unittest discover -s tests -v
```

`tests/test_core.py` 不依赖图形界面，覆盖表达式求值、隐式乘法、参数识别、定义域边界、间断点、零点分析、题库确定性和教师版 / 学生版 HTML 差异。当前共 **9 项核心回归测试**。

界面部分在开发时另行于真实 Windows 窗口和 Qt 隐藏屏幕渲染中验证：12 个预设、PNG/SVG 导出、工作区 JSON 往返、作答流程与解析、计时器、紧凑布局、100%–150% 缩放和单独看图模式。GPU 实时视口另外验证了硬件身份、实际 `OpenGL2` 绘制、GPU 下缩放/平移、CPU/GPU 即时切换与重启记忆、软件渲染器回退和绘制失败回退，以及两种后端导出哈希一致。v2.2.1 还对照了 GPU / CPU 同一视口的绘制差异、拖动重绘耗时、`SIXTYSEVEN_GPU_MSAA` 与回归导出，并重新完成 Windows 单文件构建和启动验收。截图见 `docs/screenshots/`。若修改了界面，建议同时手动走查 1440×900、1100×650 和最小 900×590 三种尺寸。

## 本地数据与隐私

- 应用不联网，无账号、无遥测、无统计上报，也不调用在线服务。
- 设置保存在 `%LOCALAPPDATA%\67函数\settings.json`；可设置环境变量 `SIXTYSEVEN_DATA_DIR` 指向其他目录，便于便携部署或测试。
- 工作区 JSON 与导出的 PNG / SVG / HTML 只写入用户主动选择的位置。
- 单文件构建会在启动时创建系统临时目录下的 `_MEI*` 临时解包目录并自动清理，此目录不应提交到版本库。

## 源码结构

```text
67函数/
├─ run_67.py                 Python / Qt 入口
├─ app/
│  ├─ qt_application.py      主窗口、侧栏、菜单、通知、指南、关于
│  ├─ qt_theme.py            设计令牌、字体、QSS 组件、响应式布局
│  ├─ qt_plot.py             矢量绘图引擎、OpenGL GPU 实时视口、CPU 回退、交互、PNG / SVG 导出
│  ├─ qt_home.py             教学工作台
│  ├─ qt_lab.py              函数实验室
│  ├─ qt_library.py          示例图库
│  ├─ qt_lesson.py           教师教案视图
│  ├─ qt_lesson_data.py      12 个场景的教案内容
│  ├─ qt_practice.py         随堂练习与打印试卷导出
│  ├─ qt_tools.py            专注计时器
│  ├─ math_engine.py         表达式解析、采样、分析（纯标准库）
│  ├─ curriculum.py          教学场景、题库、试卷 HTML（纯标准库）
│  ├─ __init__.py            版本信息
│  └─ __main__.py            模块入口
├─ assets/                   原创图标（PNG / 多尺寸 ICO）
├─ docs/screenshots/         软件界面实际截图
├─ docs/GPU_ACCELERATION.md  GPU 加速原理、回退策略、验证与排错
├─ packaging/version_info.txt
├─ tools/make_icon.py        图标生成脚本（重做图标时才需要 Pillow）
├─ tests/test_core.py        核心回归测试
├─ 67函数.spec               PyInstaller 单文件打包配置
├─ requirements.txt          运行依赖
├─ requirements-build.txt    打包依赖
├─ CHANGELOG.md              版本更新记录
├─ CONTRIBUTING.md           参与开发说明
├─ THIRD_PARTY_NOTICES.md    第三方许可提示
├─ LICENSE                   MIT
└─ README.md
```

`dist/`、`build/`、`__pycache__/`、虚拟环境和 `_MEI*` 临时目录均为本地产物，已写入 `.gitignore`，不是源码的一部分。

## 参与、许可与致谢

- 欢迎提交 Issue 或 Pull Request；开始前请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。
- 项目源码和原创图标以 [MIT License](LICENSE) 发布。
- Qt for Python（PySide6 / shiboken6）按 LGPLv3 / GPLv2 / GPLv3 / 商业许可等多许可方式提供；PyInstaller 使用 GPLv2-or-later 并带打包例外。若分发包含 Qt 的可执行文件，请自行履行对应许可义务。详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

> 67函数是教师的教学辅助工具。数值观察结果来自当前可见视窗的有限采样，仅作近似参考；涉及关键结论时请结合解析推导。显示效果因屏幕、缩放、触控硬件与系统安全设置而异。
