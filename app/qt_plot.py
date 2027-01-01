"""函数坐标平面：OpenGL GPU 实时视口 + 可回退的 QPainter 矢量渲染。

屏幕上优先把实时绘图交给 QOpenGLWidget 的 OpenGL 绘制引擎，由显卡完成
栅格化与合成；不支持硬件 OpenGL 的机器（或设置
``SIXTYSEVEN_RENDER_BACKEND=cpu``）会自动使用原来的 CPU QPainter 路径。
PNG/SVG 导出始终走独立的 CPU 矢量路径，不受窗口显示设备与驱动影响。
"""
from __future__ import annotations

import math
import os
from collections import OrderedDict
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor, QFontMetricsF, QImage, QPainter, QPainterPath, QPen, QBrush, QSurfaceFormat,
    QNativeGestureEvent,
)
from PySide6.QtWidgets import QSizePolicy, QWidget
from PySide6.QtOpenGLWidgets import QOpenGLWidget

from . import qt_theme as T
from .math_engine import build_segments, evaluate, format_number


RENDER_BACKEND_ENV = "SIXTYSEVEN_RENDER_BACKEND"
GPU_MSAA_ENV = "SIXTYSEVEN_GPU_MSAA"
GPU_MODES = {"gpu", "opengl", "gl", "on", "1", "true"}
CPU_MODES = {"cpu", "raster", "software", "off", "0", "false"}
_SOFTWARE_GL_MARKERS = (
    "llvmpipe", "softpipe", "swiftshader", "software", "gdi generic",
    "microsoft basic render", "mesa offscreen", "lavapipe",
)


def requested_plot_backend(explicit: Optional[str] = None) -> str:
    """返回 'opengl' 或 'raster'；环境变量可强制使用 CPU 兼容模式。"""
    raw = explicit if explicit is not None else os.environ.get(RENDER_BACKEND_ENV, "auto")
    mode = str(raw or "auto").strip().lower()
    if mode in CPU_MODES:
        return "raster"
    return "opengl"


def requested_gpu_msaa() -> int:
    """QOpenGLWidget 内部 FBO 的多重采样档位（默认 4×，可设 0/2/4/8 对比）。"""
    try:
        value = int(os.environ.get(GPU_MSAA_ENV, "4"))
    except (TypeError, ValueError):
        value = 4
    return value if value in (0, 2, 4, 8) else 4


def read_opengl_identity(context) -> Dict[str, str]:
    """读取当前 OpenGL 上下文的显卡信息；任何驱动异常都安全返回空信息。"""
    result: Dict[str, str] = {}
    try:
        if context is None or not context.isValid():
            return result
        funcs = context.functions()
        for key, token in (("vendor", 0x1F00), ("renderer", 0x1F01), ("version", 0x1F02)):
            value = funcs.glGetString(token)
            if isinstance(value, bytes):
                value = value.decode("utf-8", "replace")
            result[key] = str(value or "").strip()
    except Exception:
        return {}
    return result


def is_hardware_renderer(identity: Dict[str, str]) -> bool:
    """软件 OpenGL（llvmpipe / SwiftShader 等）不算 GPU 硬件加速。"""
    renderer = identity.get("renderer", "")
    vendor = identity.get("vendor", "")
    if not renderer:
        return False
    haystack = f"{vendor} {renderer}".lower()
    return not any(marker in haystack for marker in _SOFTWARE_GL_MARKERS)


class _GpuPlotViewport(QOpenGLWidget):
    """内存中的 OpenGL 子视口：不接收输入，由 PlotCanvas 统一处理交互。

    画法与 CPU 路径共用 ``paint_contents``，因此坐标、文字、曲线和标记
    完全同源；这里只是把栅格化/合成从 CPU 绘图设备换成显卡 OpenGL。
    """

    def __init__(self, owner: "PlotCanvas"):
        super().__init__(owner)
        self._owner = owner
        self._engine = ""
        # QOpenGLWidget 的内部 FBO 会按请求的多重采样抗锯齿重新分配。
        # 仅设置 QSurfaceFormat 默认值在部分 Qt/Windows 版本上不会传给子控件。
        fmt = self.format()
        samples = requested_gpu_msaa()
        if fmt.samples() != samples:
            fmt.setSamples(samples)
            self.setFormat(fmt)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAutoFillBackground(False)
        self.setUpdateBehavior(QOpenGLWidget.UpdateBehavior.PartialUpdate)
        self.setAccessibleName("函数图像（GPU 加速）")

    def initializeGL(self) -> None:
        self._owner._on_gpu_ready(read_opengl_identity(self.context()))

    def paintGL(self) -> None:
        p = QPainter(self)
        try:
            engine = p.paintEngine()
            self._engine = str(engine.type()) if engine is not None else ""
            # PlotCanvas 位于白色卡片内。先铺同色底，圆角外与卡片自然衔接，
            # 同时避免依赖 OpenGL 子控件半透明合成的平台差异。
            p.fillRect(self.rect(), QColor(T.SURFACE))
            self._owner.paint_contents(
                p, QRectF(0.0, 0.0, float(self.width()), float(self.height())),
                interactive=True,
            )
        finally:
            p.end()
        self._owner._note_gpu_paint(self._engine)


def default_view() -> Dict[str, float]:
    return {"cx": 0.0, "cy": 0.5, "xhalf": 8.5}


def _nice_step(rough: float) -> float:
    if rough <= 0 or not math.isfinite(rough):
        return 1.0
    exp = math.floor(math.log10(rough))
    base = 10.0 ** exp
    frac = rough / base
    if frac <= 1.0:
        nice = 1.0
    elif frac <= 2.0:
        nice = 2.0
    elif frac <= 5.0:
        nice = 5.0
    else:
        nice = 10.0
    return nice * base


def _tick_text(value: float, step: float) -> str:
    if abs(value) < step * 1e-7:
        return "0"
    decimals = max(0, min(4, -int(math.floor(math.log10(step))) if step < 1 else 0))
    txt = f"{value:.{decimals}f}"
    if "." in txt:
        txt = txt.rstrip("0").rstrip(".")
    return txt.replace("-", "−")


def _clip_segment_to_rect(x0: float, y0: float, x1: float, y1: float, rect: QRectF):
    """Liang–Barsky 线段裁剪；返回保留在矩形内的线段端点或 None。"""
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for p, q in (
        (-dx, x0 - rect.left()), (dx, rect.right() - x0),
        (-dy, y0 - rect.top()), (dy, rect.bottom() - y0),
    ):
        if abs(p) < 1e-15:
            if q < 0:
                return None
            continue
        r = q / p
        if p < 0:
            if r > t1:
                return None
            if r > t0:
                t0 = r
        else:
            if r < t0:
                return None
            if r < t1:
                t1 = r
    if t0 > t1:
        return None
    return x0 + t0 * dx, y0 + t0 * dy, x0 + t1 * dx, y0 + t1 * dy


class PlotCanvas(QWidget):
    viewChanged = Signal(dict)
    hovered = Signal(object)
    backendChanged = Signal()

    def __init__(self, parent=None, backend: Optional[str] = None):
        super().__init__(parent)
        self.functions: List[dict] = []
        self.params: Dict[str, float] = {}
        self.view: Dict[str, float] = default_view()
        self.home_view: Dict[str, float] = dict(self.view)
        self.active = 0
        self._hover: Optional[Tuple[float, float, int]] = None
        self._drag_pos = None
        self._drag_start = None
        self._dragging = False
        # 触屏：原生单指/双指事件由下方 event() 处理；触控板捏合走原生手势。
        self._touch_start = None
        self._gesture_start = None
        self._gesture_zoom = 0.0
        self.setMinimumHeight(340)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setAccessibleName("函数图像")
        self.setAccessibleDescription("单指或鼠标左键拖动平移，滚轮或双指捏合缩放，双击复位")
        self.setToolTip("拖动平移 · 滚轮缩放 · 双击复位")
        # 屏幕显示后端：OpenGL（默认尝试硬件 GPU）或 CPU QPainter。
        self._gpu_view: Optional[_GpuPlotViewport] = None
        self._backend = "raster"
        self._gpu_identity: Dict[str, str] = {}
        self._gpu_error = ""
        self._gpu_paint_count = 0
        self._gpu_engine = ""
        self._gpu_health_tries = 0
        self._curve_cache: "OrderedDict[tuple, list]" = OrderedDict()
        self._marker_cache: "OrderedDict[tuple, object]" = OrderedDict()
        if requested_plot_backend(backend) == "opengl":
            self._start_gpu_view()

    # ---------- rendering backend ----------
    @property
    def backend(self) -> str:
        """屏幕显示后端：'opengl' 为 GPU 加速，'raster' 为 CPU 兼容路径。"""
        return self._backend

    @property
    def gpu_identity(self) -> Dict[str, str]:
        return dict(self._gpu_identity)

    @property
    def backend_label(self) -> str:
        return "GPU 加速" if self._backend == "opengl" else "CPU 渲染"

    @property
    def backend_tooltip(self) -> str:
        if self._backend == "opengl":
            ident = self._gpu_identity
            if ident.get("renderer"):
                return (
                    "OpenGL 硬件加速 · 实时函数图像由显卡绘制\n"
                    f"{ident.get('renderer', '')}\n{ident.get('version', '')}\n"
                    "PNG / SVG 导出使用独立的 CPU 矢量渲染，保持确定一致。"
                )
            return "正在初始化 OpenGL 显卡渲染…"
        reason = self._gpu_error or "已手动选择 CPU 兼容模式"
        return (
            "CPU 矢量渲染（兼容模式）\n"
            f"{reason}\n"
            "可在 工作台 → GPU 加速看图 切换；\n"
            f"也可设置环境变量 {RENDER_BACKEND_ENV}=cpu / gpu 后启动。"
        )

    def set_backend(self, mode: str) -> bool:
        """运行时切换看图后端；返回请求是否已生效（GPU 仍会异步自检）。"""
        choice = str(mode or "").strip().lower()
        if choice in CPU_MODES:
            self._gpu_error = "已手动选择 CPU 兼容模式"
            self._fallback_to_raster()
            return self._backend == "raster"
        if choice in GPU_MODES or choice == "auto":
            if self._backend == "opengl" and self._gpu_view is not None:
                return True
            self._gpu_error = ""
            self._gpu_identity = {}
            self._gpu_paint_count = 0
            self._gpu_engine = ""
            self._gpu_health_tries = 0
            return self._start_gpu_view()
        return False

    def _start_gpu_view(self) -> bool:
        """在当前控件内嵌入 OpenGL 视口；失败时保持/回退到 CPU，不中断交互。"""
        if self._gpu_view is not None:
            return True
        try:
            view = _GpuPlotViewport(self)
            view.setGeometry(self.rect())
            self._gpu_view = view
            self._backend = "opengl"
            self._gpu_error = ""
            self.setAccessibleName("函数图像（GPU 加速）")
            view.show()
            view.raise_()
            # 真正显示并开始绘制后再自检；藏在其它标签页中时不能误判为失败。
            if self.isVisible():
                self._gpu_health_tries = 0
                QTimer.singleShot(1100, self._check_gpu_health)
            self.update()
            self.backendChanged.emit()
            return True
        except Exception as exc:
            self._gpu_error = f"OpenGL 视口创建失败：{exc}"
            self._gpu_view = None
            self._backend = "raster"
            self.backendChanged.emit()
            return False

    def _on_gpu_ready(self, identity: Dict[str, str]) -> None:
        """OpenGL 上下文就绪：只有真实硬件实现才保留 GPU 后端。"""
        if self._gpu_view is None:
            return
        if not identity or not is_hardware_renderer(identity):
            self._gpu_error = "检测到软件 OpenGL，不把它当作 GPU 加速"
            # 不在 initializeGL / paintGL 调用栈中销毁自己，等事件循环下一拍。
            QTimer.singleShot(0, self._fallback_to_raster)
            return
        self._gpu_identity = dict(identity)
        self._gpu_error = ""
        self.backendChanged.emit()
        self.update()

    def _check_gpu_health(self) -> None:
        view = self._gpu_view
        if view is None:
            return
        if not self.isVisible():
            return
        if not view.isValid() or self._gpu_paint_count == 0 or "OpenGL" not in self._gpu_engine:
            if view.isValid() and self._gpu_paint_count == 0 and self._gpu_health_tries < 2:
                self._gpu_health_tries += 1
                QTimer.singleShot(500, self._check_gpu_health)
                return
            self._gpu_error = "OpenGL 上下文未通过绘制自检，已回退 CPU"
            self._fallback_to_raster()

    def _fallback_to_raster(self) -> None:
        view, self._gpu_view = self._gpu_view, None
        if view is not None:
            try:
                view.hide()
                view.setParent(None)
                view.deleteLater()
            except RuntimeError:
                pass
        self.setAccessibleName("函数图像")
        self._gpu_engine = ""
        self._gpu_identity = {}
        if self._backend != "raster":
            self._backend = "raster"
            self.backendChanged.emit()
        self.update()

    def _note_gpu_paint(self, engine: str) -> None:
        self._gpu_paint_count += 1
        self._gpu_engine = engine

    def _param_key(self) -> tuple:
        return tuple(float(self.params.get(name, 1.0)) for name in ("a", "b", "c", "d"))

    def _segments_for(self, tree, xmin: float, xmax: float, count: int):
        """同一函数、参数、窗口与采样密度的曲线分段只计算一次。"""
        key = (tree, self._param_key(), xmin, xmax, count)
        try:
            segs = self._curve_cache.pop(key)
        except (KeyError, TypeError):
            segs = build_segments(tree, self.params, xmin, xmax, count)
        self._curve_cache[key] = segs
        if len(self._curve_cache) > 24:
            self._curve_cache.popitem(last=False)
        return segs

    def _analysis_for(self, tree, xmin: float, xmax: float, sample_count: int):
        key = (tree, self._param_key(), xmin, xmax, sample_count)
        try:
            an = self._marker_cache.pop(key)
        except (KeyError, TypeError):
            from .math_engine import analyze_function
            an = analyze_function(tree, self.params, xmin, xmax, sample_count)
        self._marker_cache[key] = an
        if len(self._marker_cache) > 24:
            self._marker_cache.popitem(last=False)
        return an

    # ---------- public API ----------
    def set_data(self, functions: List[dict], params: Dict[str, float], active: int = 0) -> None:
        self.functions = functions
        self.params = params
        self.active = active
        self._hover = None
        self._curve_cache.clear()
        self._marker_cache.clear()
        self.update()

    def set_view(self, view: Dict[str, float], home: Optional[Dict[str, float]] = None) -> None:
        try:
            self.view = {
                "cx": float(view.get("cx", 0.0)),
                "cy": float(view.get("cy", 0.5)),
                "xhalf": max(0.1, float(view.get("xhalf", 8.5))),
            }
        except (TypeError, ValueError):
            self.view = default_view()
        if home is not None:
            self.home_view = {
                "cx": float(home.get("cx", 0.0)), "cy": float(home.get("cy", 0.5)),
                "xhalf": max(0.1, float(home.get("xhalf", 8.5))),
            }
        self.update()

    def reset_view(self, emit: bool = True) -> None:
        self.view = dict(self.home_view)
        self._hover = None
        self.update()
        if emit:
            self.viewChanged.emit(dict(self.view))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._gpu_view is not None:
            self._gpu_view.setGeometry(self.rect())
            self._gpu_view.update()
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        if self._gpu_view is not None:
            self._gpu_view.setGeometry(self.rect())
            self._gpu_view.update()
            self._gpu_health_tries = 0
            QTimer.singleShot(1100, self._check_gpu_health)

    # ---------- geometry ----------
    def _plot_rect(self, rect: QRectF) -> QRectF:
        w, h = rect.width(), rect.height()
        return QRectF(rect.left() + 54, rect.top() + 24, max(40.0, w - 82), max(40.0, h - 90))

    def _range_for_rect(self, rect: QRectF) -> Tuple[float, float, float, float, float]:
        """按给定的绘图区计算数据窗口，屏幕绘制与图片导出共用同一几何。"""
        xh = max(0.05, float(self.view["xhalf"]))
        ppu = rect.width() / (2.0 * xh)
        yh = rect.height() / (2.0 * ppu)
        return self.view["cx"] - xh, self.view["cx"] + xh, self.view["cy"] - yh, self.view["cy"] + yh, ppu

    def _range(self) -> Tuple[float, float, float, float, float]:
        return self._range_for_rect(self._plot_rect(QRectF(self.rect())))

    def _to_px(self, x: float, y: float, rect: QRectF) -> Tuple[float, float]:
        cx, cy = self.view["cx"], self.view["cy"]
        xh = max(0.05, float(self.view["xhalf"]))
        ppu = rect.width() / (2.0 * xh)
        yh = rect.height() / (2.0 * ppu)
        return (rect.left() + (x - cx + xh) * ppu, rect.top() + (cy + yh - y) * ppu)

    def _set_zoom(self, xhalf_new: float, anchor_px: Optional[Tuple[float, float]] = None) -> None:
        xh_old = max(0.05, float(self.view["xhalf"]))
        xh_new = min(90.0, max(0.5, xhalf_new))
        if xh_new == xh_old:
            return
        cx, cy, xh = self.view["cx"], self.view["cy"], xh_old
        if anchor_px is not None:
            rect = self._plot_rect(QRectF(self.rect()))
            px, py = anchor_px
            ratio = (px - rect.left()) / max(1.0, rect.width()) - 0.5
            ppu_old = rect.width() / (2.0 * xh)
            ppu_new = rect.width() / (2.0 * xh_new)
            yh_old = rect.height() / (2.0 * ppu_old)
            yh_new = rect.height() / (2.0 * ppu_new)
            yfrac = (py - rect.top()) / max(1.0, rect.height()) - 0.5
            # keep the point under cursor fixed
            x_at = cx + ratio * 2 * xh
            y_at = cy - yfrac * 2 * yh_old
            cx = x_at - ratio * 2 * xh_new
            cy = y_at + yfrac * 2 * yh_new
        self.view = {"cx": cx, "cy": cy, "xhalf": xh_new}
        self._hover = None
        self.update()
        self.viewChanged.emit(dict(self.view))

    # ---------- input ----------
    def event(self, event):
        """触屏多指缩放、单指平移；不依赖鼠标模拟，手指粗也应跟手。"""
        et = event.type()
        if et == QEvent.Type.TouchBegin:
            pts = list(event.points())
            if len(pts) >= 2:
                self._touch_start = self._pinch_state(pts)
            elif len(pts) == 1:
                self._touch_start = {"mode": "pan", "id": pts[0].id(),
                                     "pos": QPointF(pts[0].position()), "view": dict(self.view)}
            self._hover = None
            event.accept()
            return True
        if et in (QEvent.Type.TouchUpdate, QEvent.Type.TouchEnd):
            pts = list(event.points())
            if len(pts) >= 2:
                if not self._touch_start or self._touch_start.get("mode") != "pinch":
                    self._touch_start = self._pinch_state(pts)
                st = self._touch_start
                dist = self._pair_distance(pts)
                if dist > 4:
                    fac = max(0.2, min(5.0, st["dist"] / dist))
                    mid = self._pair_mid(pts)
                    self._set_zoom(st["xhalf"] * fac, (mid.x(), mid.y()))
                event.accept()
                return True
            if len(pts) == 1:
                st = self._touch_start
                if not st or st.get("mode") != "pan":
                    self._touch_start = {"mode": "pan", "id": pts[0].id(),
                                         "pos": QPointF(pts[0].position()), "view": dict(self.view)}
                st = self._touch_start
                pos = pts[0].position()
                rect = self._plot_rect(QRectF(self.rect()))
                ppu = rect.width() / (2.0 * max(0.05, st["view"]["xhalf"]))
                dx = (pos.x() - st["pos"].x()) / ppu
                dy = (pos.y() - st["pos"].y()) / ppu
                self.view = {"cx": st["view"]["cx"] - dx, "cy": st["view"]["cy"] + dy,
                             "xhalf": st["view"]["xhalf"]}
                self._hover = None
                self.update()
                self.viewChanged.emit(dict(self.view))
                event.accept()
                return True
            self._touch_start = None
            event.accept()
            return True
        if et == QEvent.Type.TouchCancel:
            self._touch_start = None
            event.accept()
            return True
        if isinstance(event, QNativeGestureEvent):
            typ = event.gestureType()
            if typ == Qt.NativeGestureType.BeginNativeGesture:
                self._gesture_start = dict(self.view)
                self._gesture_zoom = 0.0
                event.accept()
                return True
            if typ == Qt.NativeGestureType.ZoomNativeGesture and self._gesture_start is not None:
                self._gesture_zoom += float(event.value())
                factor = 1.0 / max(0.1, 1.0 + self._gesture_zoom)
                pos = event.position()
                self._set_zoom(self._gesture_start["xhalf"] * factor, (pos.x(), pos.y()))
                event.accept()
                return True
            if typ == Qt.NativeGestureType.PanNativeGesture and self._gesture_start is not None:
                delta = event.delta()
                rect = self._plot_rect(QRectF(self.rect()))
                ppu = rect.width() / (2.0 * max(0.05, self._gesture_start["xhalf"]))
                self.view = {"cx": self._gesture_start["cx"] - delta.x() / ppu,
                             "cy": self._gesture_start["cy"] + delta.y() / ppu,
                             "xhalf": self._gesture_start["xhalf"]}
                self._hover = None
                self.update()
                self.viewChanged.emit(dict(self.view))
                event.accept()
                return True
            if typ == Qt.NativeGestureType.EndNativeGesture:
                self._gesture_start = None
                event.accept()
                return True
        return super().event(event)

    @staticmethod
    def _pair_distance(pts) -> float:
        p1, p2 = pts[0].position(), pts[1].position()
        return math.hypot(p2.x() - p1.x(), p2.y() - p1.y())

    @staticmethod
    def _pair_mid(pts) -> QPointF:
        p1, p2 = pts[0].position(), pts[1].position()
        return QPointF((p1.x() + p2.x()) / 2.0, (p1.y() + p2.y()) / 2.0)

    def _pinch_state(self, pts) -> dict:
        return {"mode": "pinch", "ids": (pts[0].id(), pts[1].id()),
                "dist": max(4.0, self._pair_distance(pts)),
                "xhalf": float(self.view["xhalf"])}

    def wheelEvent(self, event):
        steps = event.angleDelta().y() / 120.0
        if abs(steps) < 1e-6:
            event.ignore()
            return
        pos = event.position()
        factor = 0.88 ** steps
        self._set_zoom(float(self.view["xhalf"]) * factor, (pos.x(), pos.y()))
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self._dragging = True
            self._drag_pos = event.position()
            self._drag_start = dict(self.view)
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        pos = event.position()
        if self._dragging and self._drag_pos is not None and self._drag_start is not None:
            rect = self._plot_rect(QRectF(self.rect()))
            ppu = rect.width() / (2.0 * max(0.05, self._drag_start["xhalf"]))
            dx = (pos.x() - self._drag_pos.x()) / ppu
            dy = -(pos.y() - self._drag_pos.y()) / ppu
            self.view = {"cx": self._drag_start["cx"] - dx, "cy": self._drag_start["cy"] - dy,
                         "xhalf": self._drag_start["xhalf"]}
            self._hover = None
            self.update()
            self.viewChanged.emit(dict(self.view))
            event.accept()
            return
        rect = self._plot_rect(QRectF(self.rect()))
        if rect.contains(pos):
            x = self.view["cx"] + ((pos.x() - rect.left()) / rect.width() - 0.5) * 2.0 * self.view["xhalf"]
            fn = self._active_function()
            y = None
            if fn is not None and fn.get("tree") is not None:
                try:
                    y = evaluate(fn["tree"], x, self.params)
                except Exception:
                    y = None
            if y is not None and math.isfinite(y):
                self._hover = (x, float(y), int(fn.get("slot", 0)))
            else:
                self._hover = None
        else:
            self._hover = None
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._dragging:
            self._dragging = False
            self._drag_pos = None
            self._drag_start = None
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            self.reset_view()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def leaveEvent(self, event):
        self._hover = None
        self.update()
        super().leaveEvent(event)

    def keyPressEvent(self, event):
        key = event.key()
        rect = self._plot_rect(QRectF(self.rect()))
        center = (rect.center().x(), rect.center().y())
        if key in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
            self._set_zoom(self.view["xhalf"] * 0.85, center)
        elif key == Qt.Key.Key_Minus:
            self._set_zoom(self.view["xhalf"] / 0.85, center)
        elif key in (Qt.Key.Key_0, Qt.Key.Key_Home):
            self.reset_view()
        elif key in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down):
            d = self.view["xhalf"] * 0.08
            ratio = rect.height() / rect.width()
            v = dict(self.view)
            if key == Qt.Key.Key_Left:
                v["cx"] -= d
            elif key == Qt.Key.Key_Right:
                v["cx"] += d
            elif key == Qt.Key.Key_Up:
                v["cy"] += d * ratio
            else:
                v["cy"] -= d * ratio
            self.view = v
            self.update()
            self.viewChanged.emit(dict(v))
        else:
            super().keyPressEvent(event)
            return
        event.accept()

    def _active_function(self) -> Optional[dict]:
        for fn in self.functions:
            if int(fn.get("slot", -1)) == int(self.active):
                return fn
        return None

    # ---------- painting ----------
    def paintEvent(self, event):
        if self._gpu_view is not None:
            # 真正的像素由 OpenGL 子视口绘制；这里只安排下一帧即可。
            self._gpu_view.update()
            return
        p = QPainter(self)
        try:
            self.paint_contents(p, QRectF(self.rect()), interactive=True)
        finally:
            p.end()

    def paint_contents(self, p: QPainter, bounds: QRectF, interactive: bool = True,
                       background: str = "#FCFAF5", radius: float = 16.0) -> None:
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        clip = QPainterPath()
        if radius > 0:
            clip.addRoundedRect(bounds, radius, radius)
        else:
            clip.addRect(bounds)
        p.setClipPath(clip)
        p.fillRect(bounds, QColor(background))
        rect = self._plot_rect(bounds)
        xmin, xmax, ymin, ymax, ppu = self._range_for_rect(rect)
        f_ratio = bounds.height() / 390.0
        fs = max(8.0, min(12.5, 8.9 * f_ratio + 1.2))
        tick_font = T.num(fs, 400)
        small_font = T.ui(max(8.0, min(11.5, fs)), 500)
        tick_metrics = QFontMetricsF(tick_font)

        # 网格
        step_x = _nice_step((xmax - xmin) / max(4, int(rect.width() / 88)))
        step_y = _nice_step((ymax - ymin) / max(3, int(rect.height() / 56)))
        if step_x <= 0 or step_y <= 0:
            p.restore()
            return
        grid_pen = QPen(QColor("#ECE5D8"), 1.0)
        p.setPen(grid_pen)
        n0 = math.floor(xmin / step_x)
        n1 = math.ceil(xmax / step_x)
        for i in range(n0, n1 + 1):
            x = i * step_x
            if x < xmin - 1e-9 or x > xmax + 1e-9:
                continue
            px = self._to_px(x, 0, rect)[0]
            if abs(x) > step_x * 1e-7:
                p.drawLine(QPointF(px, rect.top()), QPointF(px, rect.bottom()))
        m0, m1 = math.floor(ymin / step_y), math.ceil(ymax / step_y)
        for j in range(m0, m1 + 1):
            y = j * step_y
            if y < ymin - 1e-9 or y > ymax + 1e-9:
                continue
            py = self._to_px(0, y, rect)[1]
            if abs(y) > step_y * 1e-7:
                p.drawLine(QPointF(rect.left(), py), QPointF(rect.right(), py))

        # 坐标轴和箭头
        axis_pen = QPen(QColor("#6E7D8E"), 1.5)
        p.setPen(axis_pen)
        ox = max(rect.left(), min(rect.right(), self._to_px(0, 0, rect)[0]))
        oy = max(rect.top(), min(rect.bottom(), self._to_px(0, 0, rect)[1]))
        p.drawLine(QPointF(rect.left(), oy), QPointF(rect.right(), oy))
        p.drawLine(QPointF(ox, rect.bottom()), QPointF(ox, rect.top()))
        p.setBrush(QBrush(QColor("#6E7D8E")))
        p.setPen(Qt.PenStyle.NoPen)
        arr = 5.5 * max(0.85, min(1.3, f_ratio))
        p.drawPolygon([QPointF(rect.right(), oy), QPointF(rect.right() - arr * 1.5, oy - arr),
                       QPointF(rect.right() - arr * 1.5, oy + arr)])
        p.drawPolygon([QPointF(ox, rect.top()), QPointF(ox - arr, rect.top() + arr * 1.5),
                       QPointF(ox + arr, rect.top() + arr * 1.5)])

        # 刻度文字（跳过与原点重叠的零）
        p.setFont(tick_font)
        p.setPen(QColor("#7D8896"))
        for i in range(n0, n1 + 1):
            x = i * step_x
            if abs(x) < step_x * 1e-7 or x < xmin - 1e-9 or x > xmax + 1e-9:
                continue
            px = self._to_px(x, 0, rect)[0]
            txt = _tick_text(x, step_x)
            w = tick_metrics.horizontalAdvance(txt)
            # 若 x 轴在底部附近，刻度仍紧邻轴线下方；否则带小竖线辅助
            y = oy + tick_metrics.ascent() + 5
            if y > rect.bottom() + tick_metrics.height() + 2:
                y = rect.bottom() + tick_metrics.ascent() + 1
            p.drawText(QPointF(px - w / 2, y), txt)
        for j in range(m0, m1 + 1):
            y = j * step_y
            if abs(y) < step_y * 1e-7 or y < ymin - 1e-9 or y > ymax + 1e-9:
                continue
            py = self._to_px(0, y, rect)[1]
            txt = _tick_text(y, step_y)
            w = tick_metrics.horizontalAdvance(txt)
            x = rect.left() - w - 9
            if x < bounds.left() + 2:
                continue
            p.drawText(QPointF(x, py + tick_metrics.ascent() / 2 - 1.5), txt)
        if rect.left() <= ox <= rect.right() and rect.top() <= oy <= rect.bottom():
            p.drawText(QPointF(ox - 13, oy + tick_metrics.ascent() + 3), "O")
        p.setFont(T.ui(max(8.5, fs), 500, italic=True))
        if ox <= rect.right() - 18:
            p.setPen(QColor("#526174"))
            p.drawText(QPointF(rect.right() - 4, oy - 10), "x")
        if rect.top() + 12 <= rect.bottom():
            p.setPen(QColor("#526174"))
            p.drawText(QPointF(ox + 10, rect.top() + 12), "y")

        # 曲线：矢量笔画，圆角连接；开启抗锯齿后在高分屏/导出中清晰
        for fn in self.functions:
            if not fn.get("visible", True) or fn.get("tree") is None:
                continue
            color = QColor(fn.get("color", T.CURVE_COLORS[0]))
            is_active = int(fn.get("slot", -1)) == int(self.active)
            if not is_active:
                color.setAlpha(130)
            pen = QPen(color, 3.3 if is_active else 2.35)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            count = max(420, int(rect.width() * 1.7))
            try:
                segs = self._segments_for(fn["tree"], xmin, xmax, count)
            except Exception:
                continue
            # 先裁剪线段、保留与绘图区的真实交点，再交给 QPainter 描边。
            # 不能直接丢弃窗口外的采样点：靠近坐标轴/边界时，陡峭的一段
            # 两端像素坐标都可能在外，简单丢点会把曲线末端一起丢掉。
            path = self._clipped_curve_path(segs, rect)
            p.save()
            p.setClipRect(rect.adjusted(-2, -2, 2, 2))
            p.drawPath(path)
            p.restore()

        # 当前函数的零点/极值标记（若在窗口内）
        fn = self._active_function()
        if fn is not None and fn.get("visible", True) and fn.get("tree") is not None:
            self._draw_markers(p, rect, fn)

        # 悬浮读数
        if interactive and self._hover is not None:
            self._draw_hover(p, rect, bounds, fs, f_ratio)

        # 底部：观察窗口 + 图例
        p.setFont(small_font)
        # 导出图在观察窗口一行下面还有单独的署名行；给它留出足够的行距，
        # 否则在 1600×1000 等放大画布上两行文字会重叠。交互画布没有署名行。
        footer_gap = 38 if not interactive else 22
        base_y = bounds.bottom() - footer_gap * max(0.9, min(1.15, f_ratio))
        left_text = f"观察窗口   [{format_number(xmin, 2)}, {format_number(xmax, 2)}] × [{format_number(ymin, 2)}, {format_number(ymax, 2)}]"
        p.setPen(QColor("#576579"))
        p.drawText(QPointF(bounds.left() + 23, base_y), left_text)
        fm = QFontMetricsF(small_font)
        legend_right = bounds.right() - 21
        for fn2 in reversed(self.functions):
            if not fn2.get("visible", True) or fn2.get("tree") is None:
                continue
            txt = fn2.get("short", f"f{fn2.get('slot', 0) + 1}(x)")
            tw = fm.horizontalAdvance(txt)
            if legend_right - tw - 18 < bounds.left() + 220 + fm.horizontalAdvance(left_text) * 0:
                break
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(fn2.get("color", T.CURVE_COLORS[0])))
            p.drawEllipse(QPointF(legend_right - tw - 6, base_y - fm.ascent() * 0.35), 4.0, 4.0)
            p.setPen(QColor("#576579"))
            p.drawText(QPointF(legend_right - tw, base_y), txt)
            legend_right -= tw + 30

        if not interactive:
            p.setFont(T.ui(9.2, 500))
            p.setPen(QColor("#7A8594"))
            p.drawText(QPointF(bounds.left() + 23, bounds.bottom() - 8), "67函数  ·  函数图像")
        p.restore()

    def _clipped_curve_path(self, segs, rect: QRectF, pad: float = 4.0) -> QPainterPath:
        """把数据坐标折线逐段裁剪到绘图区，保留边界交点。"""
        path = QPainterPath()
        clip = rect.adjusted(-pad, -pad, pad, pad)
        for seg in segs:
            last_x: Optional[float] = None
            last_y: Optional[float] = None
            for i in range(1, len(seg)):
                ax, ay = self._to_px(seg[i - 1][0], seg[i - 1][1], rect)
                bx, by = self._to_px(seg[i][0], seg[i][1], rect)
                if not all(math.isfinite(v) for v in (ax, ay, bx, by)):
                    last_x = last_y = None
                    continue
                clipped = _clip_segment_to_rect(ax, ay, bx, by, clip)
                if clipped is None:
                    last_x = last_y = None
                    continue
                cx, cy, dx, dy = clipped
                if last_x is None or abs(last_x - cx) > 0.02 or abs(last_y - cy) > 0.02:
                    path.moveTo(cx, cy)
                path.lineTo(dx, dy)
                last_x, last_y = dx, dy
        return path

    def _draw_markers(self, p: QPainter, rect: QRectF, fn: dict) -> None:
        try:
            xmin, xmax, ymin, ymax, _ = self._range_for_rect(rect)
            an = self._analysis_for(fn["tree"], xmin, xmax, 520)
        except Exception:
            return
        p.save()
        p.setClipRect(rect.adjusted(-5, -5, 5, 5))
        for z in an.zeros[:12]:
            if xmin <= z <= xmax:
                px, py = self._to_px(z, 0.0, rect)
                if py < rect.top() - 1 or py > rect.bottom() + 1:
                    continue
                p.setPen(QPen(QColor("#FFFFFF"), 2.6))
                p.setBrush(QColor("#FFFFFF"))
                p.drawEllipse(QPointF(px, py), 5.2, 5.2)
                p.setPen(QPen(QColor(self._active_color()), 2.0))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(QPointF(px, py), 5.2, 5.2)
        for ex in an.extrema[:16]:
            exx, exy = ex["x"], ex["y"]
            if xmin <= exx <= xmax and ymin <= exy <= ymax:
                px, py = self._to_px(exx, exy, rect)
                if not rect.contains(QPointF(px, py)):
                    continue
                col = QColor(self._active_color())
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor("#FFFDF9"))
                p.drawEllipse(QPointF(px, py), 5.6, 5.6)
                p.setPen(QPen(col, 2.1))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(QPointF(px, py), 5.6, 5.6)
                p.drawLine(QPointF(px - 2.3, py), QPointF(px + 2.3, py))
                p.drawLine(QPointF(px, py - 2.3), QPointF(px, py + 2.3))
        p.restore()

    def _active_color(self) -> str:
        fn = self._active_function()
        return fn.get("color", T.ACCENT) if fn else T.ACCENT

    def _draw_hover(self, p: QPainter, rect: QRectF, bounds: QRectF, fs: float, f_ratio: float) -> None:
        try:
            x, y, slot = self._hover
            px, py = self._to_px(x, y, rect)
            color = QColor(self._active_color())
            p.save()
            p.setClipRect(rect.adjusted(-3, -3, 3, 3))
            pen = QPen(QColor(color.red(), color.green(), color.blue(), 120), 1.25, Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.drawLine(QPointF(px, rect.top()), QPointF(px, rect.bottom()))
            p.setPen(QPen(color, 2.3))
            p.setBrush(QColor("#FFFFFF"))
            p.drawEllipse(QPointF(px, py), 5.5, 5.5)
            p.restore()
            fn = self._active_function()
            name = fn.get("name", "f(x)") if fn else "f(x)"
            txt = f"x = {format_number(x, 2)}    {name} = {format_number(y, 3)}"
            f = T.num(max(8.6, min(12.3, 9.4 * f_ratio + 1.0)), 500)
            fm = QFontMetricsF(f)
            tw = fm.horizontalAdvance(txt)
            bw, bh = tw + 24, fm.height() + 15
            bx = px + 14
            if bx + bw > bounds.right() - 12:
                bx = px - bw - 14
            bx = max(bounds.left() + 12, bx)
            by = py - bh - 14
            if by < bounds.top() + 10:
                by = py + 14
            by = min(by, bounds.bottom() - bh - 38)
            box = QPainterPath()
            box.addRoundedRect(QRectF(bx, by, bw, bh), 8, 8)
            p.fillPath(box, QColor(T.NAVY))
            p.setFont(f)
            p.setPen(QColor("#FFFFFF"))
            p.drawText(QRectF(bx, by, bw, bh), Qt.AlignmentFlag.AlignCenter, txt)
        except Exception:
            pass

    # ---------- export ----------
    def render_image(self, width: int = 1600, height: int = 1000, radius: float = 0.0) -> QImage:
        image = QImage(int(width), int(height), QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(QColor("#FCFAF5"))
        p = QPainter(image)
        try:
            self.paint_contents(p, QRectF(0, 0, width, height), interactive=False, radius=radius)
        finally:
            p.end()
        return image

    def paint_export(self, p: QPainter, width: int = 1600, height: int = 1000) -> None:
        self.paint_contents(p, QRectF(0, 0, width, height), interactive=False, radius=0.0)
