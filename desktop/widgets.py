"""Small custom-painted widgets (charts / meters) — no heavy deps."""

from __future__ import annotations

from PyQt5.QtCore import Qt, QRectF
from PyQt5.QtCore import QPointF
from PyQt5.QtGui import QColor, QPainter, QPen, QPolygonF
from PyQt5.QtWidgets import QSizePolicy, QWidget

from desktop.formatting import clamp_percent


class LineChart(QWidget):
    """Multi-series line/area chart. Series: [(values, hex_color, fill_alpha)].

    ``fill_alpha`` 0 disables the gradient fill (use 0 for secondary lines).
    """

    def __init__(self, y_max: float | None = None, fixed_min: float = 0.0, parent=None):
        super().__init__(parent)
        self._series: list[tuple[list[float], str, int]] = []
        self._y_max = y_max
        self._y_min = fixed_min
        self.setMinimumHeight(90)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)

    def set_series(self, series: list[tuple[list[float], str, int]]) -> None:
        self._series = series
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect()
        w, h = rect.width(), rect.height()
        if w < 8 or h < 8 or not self._series:
            super().paintEvent(event)
            return

        all_values = [v for values, _, _ in self._series for v in values]
        if not all_values:
            super().paintEvent(event)
            return
        y_max = self._y_max
        if y_max is None:
            y_max = max(all_values) * 1.15 or 1.0
        y_min = self._y_min
        span = (y_max - y_min) or 1.0

        # Dashed horizontal gridlines (mirrors the HTML wave stage).
        grid_pen = QPen(QColor(210, 210, 215, 140))
        grid_pen.setStyle(Qt.DashLine)
        painter.setPen(grid_pen)
        for i in range(1, 5):
            y = h * i / 5
            painter.drawLine(0, int(y), w, int(y))

        pad_x = 2.0
        avail_w = w - 2 * pad_x
        for values, color, fill_alpha in self._series:
            if len(values) < 1:
                continue
            col = QColor(color)
            points = []
            for idx, raw in enumerate(values):
                frac_x = idx / (len(values) - 1) if len(values) > 1 else 0.0
                x = pad_x + frac_x * avail_w
                frac_y = (clamp_value(raw, y_min, y_max) - y_min) / span
                y = h - frac_y * (h - 4) - 2
                points.append((x, y))

            if fill_alpha > 0 and len(points) > 1:
                fill = QColor(col)
                fill.setAlpha(fill_alpha)
                painter.setPen(Qt.NoPen)
                painter.setBrush(fill)
                polygon = QPolygonF()
                polygon.append(QPointF(points[0][0], h))
                for x, y in points:
                    polygon.append(QPointF(x, y))
                polygon.append(QPointF(points[-1][0], h))
                painter.drawPolygon(polygon)

            pen = QPen(col)
            pen.setWidthF(2.0)
            pen.setJoinStyle(Qt.RoundJoin)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            for (x1, y1), (x2, y2) in zip(points, points[1:]):
                painter.drawLine(int(x1), int(y1), int(x2), int(y2))
            if len(points) == 1:
                painter.drawPoint(int(points[0][0]), int(points[0][1]))

        painter.end()
        super().paintEvent(event)


def clamp_value(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(value or 0.0)))


class MeterBar(QWidget):
    """Thin rounded progress bar matching the HTML KPI bars."""

    def __init__(self, color: str = "#007AFF", parent=None):
        super().__init__(parent)
        self._value = 0.0
        self._color = color
        self.setFixedHeight(8)
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)

    def set_value(self, percent: float) -> None:
        self._value = clamp_percent(percent)
        self.update()

    def set_color(self, color: str) -> None:
        self._color = color
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#E8E8ED"))
        painter.drawRoundedRect(rect, 4, 4)
        fill_w = rect.width() * self._value / 100.0
        if fill_w > 6:
            painter.setBrush(QColor(self._color))
            painter.drawRoundedRect(QRectF(rect.x(), rect.y(), fill_w, rect.height()), 4, 4)
        painter.end()
        super().paintEvent(event)
