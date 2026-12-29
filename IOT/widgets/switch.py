from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, pyqtProperty, QRectF
from PyQt5.QtGui import QColor, QPainter, QBrush
from PyQt5.QtWidgets import QAbstractButton


class ToggleSwitch(QAbstractButton):
    """Nút gạt bật/tắt tự vẽ bằng QPainter với hiệu ứng trượt mượt."""

    def __init__(
        self,
        checked: bool = False,
        on_color: str = "#0b63b6",
        off_color: str = "#b9cadb",
        width: int = 50,
        height: int = 28,
        parent=None,
    ):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(width, height)

        self._on_color = QColor(on_color)
        self._off_color = QColor(off_color)
        self._offset = 1.0 if checked else 0.0

        self._anim = QPropertyAnimation(self, b"offset", self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.InOutCubic)

        self.toggled.connect(self._start_anim)

    def _get_offset(self) -> float:
        return self._offset

    def _set_offset(self, value: float):
        self._offset = value
        self.update()

    offset = pyqtProperty(float, fget=_get_offset, fset=_set_offset)

    def _start_anim(self, checked: bool):
        self._anim.stop()
        self._anim.setStartValue(self._offset)
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()

    def _lerp_color(self, c1: QColor, c2: QColor, t: float) -> QColor:
        return QColor(
            int(c1.red() + (c2.red() - c1.red()) * t),
            int(c1.green() + (c2.green() - c1.green()) * t),
            int(c1.blue() + (c2.blue() - c1.blue()) * t),
        )

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)

        w, h = self.width(), self.height()
        radius = h / 2

        # Nền thanh gạt chuyển màu theo trạng thái
        track_color = self._lerp_color(self._off_color, self._on_color, self._offset)
        p.setBrush(QBrush(track_color))
        p.drawRoundedRect(QRectF(0, 0, w, h), radius, radius)

        # Nút tròn trắng trượt qua lại
        margin = 3.0
        knob_d = h - 2 * margin
        knob_x = margin + self._offset * (w - knob_d - 2 * margin)

        # Bóng nhẹ dưới nút tròn
        p.setBrush(QColor(0, 0, 0, 30))
        p.drawEllipse(QRectF(knob_x, margin + 1, knob_d, knob_d))

        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(knob_x, margin, knob_d, knob_d))