import math
from pathlib import Path
import qtawesome as qta
from PyQt5.QtCore import Qt, QRectF, QTimer, pyqtSignal
from PyQt5.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PyQt5.QtWidgets import (
    QFrame,
    QWidget,
    QLabel,
    QPushButton,
    QHBoxLayout,
    QVBoxLayout,
    QDialog,
    QFormLayout,
    QSpinBox,
    QDialogButtonBox,
)

from theme import COLORS, apply_shadow
from widgets.switch import ToggleSwitch


class ImagePanel(QWidget):
    """Khung vẽ ảnh nền bo góc, giữ nguyên tỉ lệ, có lớp phủ mờ nhẹ cho dễ đọc."""

    def __init__(self, image_path: Path, overlay_alpha: int = 75, parent=None):
        super().__init__(parent)
        self._pixmap = QPixmap(str(image_path)) if Path(image_path).exists() else QPixmap()
        self._overlay_alpha = overlay_alpha

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(rect, 18, 18)
        p.setClipPath(path)

        if not self._pixmap.isNull():
            scaled = self._pixmap.scaled(
                self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
            )
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            p.drawPixmap(x, y, scaled)
        else:
            p.fillRect(rect, QColor("#e8f2fc"))

        if self._overlay_alpha > 0:
            p.fillRect(rect, QColor(235, 245, 255, self._overlay_alpha))


class LivePulseDot(QWidget):
    """Chấm tròn radar nhấp nháy cho trạng thái 'Đang trực tiếp'."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(16, 16)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._phase = 0.0
        self._active = True
        self._color = QColor("#16a34a")

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(45)

    def set_active(self, active: bool, color: str = None):
        self._active = active
        if color:
            self._color = QColor(color)
        else:
            self._color = QColor("#16a34a" if active else COLORS["primary"])
        if active:
            if not self._timer.isActive():
                self._timer.start(45)
        else:
            self._timer.stop()
            self._phase = 0.0
        self.update()

    def _tick(self):
        self._phase = (self._phase + 0.05) % 1.0
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, cy = self.width() / 2.0, self.height() / 2.0

        if self._active:
            ring_r = 3.5 + self._phase * 4.5
            ring_alpha = int((1.0 - self._phase) * 140)
            ring_c = QColor(self._color)
            ring_c.setAlpha(ring_alpha)
            p.setPen(Qt.NoPen)
            p.setBrush(ring_c)
            p.drawEllipse(QRectF(cx - ring_r, cy - ring_r, ring_r * 2, ring_r * 2))

        p.setPen(Qt.NoPen)
        p.setBrush(self._color)
        p.drawEllipse(QRectF(cx - 3.3, cy - 3.3, 6.6, 6.6))


class AnimatedDeviceIcon(QWidget):
    """Ô icon thiết bị có hoạt hình mượt khi bật (spin / ripple / mist / glow)."""

    def __init__(
        self,
        icon_name: str,
        active_color: str,
        active_bg: str,
        anim_type: str = "glow",
        parent=None,
    ):
        super().__init__(parent)
        self.setFixedSize(58, 58)
        self._active_color = QColor(active_color)
        self._active_bg = QColor(active_bg)
        self._off_bg = QColor("#eef4fa")
        self._anim_type = anim_type

        # Cache pixmap lớn để hiển thị rõ nét & không tạo lại mỗi khung hình
        self._pix_on = qta.icon(icon_name, color=active_color).pixmap(30, 30)
        self._pix_off = qta.icon(icon_name, color="#64748b").pixmap(30, 30)

        self._active = False
        self._phase = 0.0
        self._angle = 0.0
        self._speed = 0.0  # Dùng cho quạt quay nhanh dần / dừng chậm dần

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def set_active(self, active: bool):
        self._active = active
        if not self._timer.isActive():
            self._timer.start(30)
        self.update()

    def _tick(self):
        if self._anim_type == "spin":
            target_speed = 11.0 if self._active else 0.0
            self._speed += (target_speed - self._speed) * 0.12
            if not self._active and self._speed < 0.15:
                self._speed = 0.0
                self._timer.stop()
            else:
                self._angle = (self._angle + self._speed) % 360.0
        else:
            if self._active:
                self._phase = (self._phase + 0.04) % 1.0
            else:
                self._phase = 0.0
                self._timer.stop()
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)

        rect = QRectF(self.rect())
        w, h = rect.width(), rect.height()
        cx, cy = w / 2.0, h / 2.0

        # Cắt bo góc nền badge
        clip = QPainterPath()
        clip.addRoundedRect(rect, 16, 16)
        p.setClipPath(clip)

        # Nền ô icon
        bg = self._active_bg if self._active else self._off_bg
        p.fillRect(rect, bg)

        # Hiệu ứng đặc trưng khi thiết bị đang bật
        if self._active:
            if self._anim_type == "ripple":
                for offset in (0.0, 0.5):
                    t = (self._phase + offset) % 1.0
                    r = 8.0 + t * 21.0
                    c = QColor(self._active_color)
                    c.setAlpha(int((1.0 - t) * 125))
                    p.setPen(QPen(c, 2.2))
                    p.setBrush(Qt.NoBrush)
                    p.drawEllipse(QRectF(cx - r, cy - r, r * 2, r * 2))

            elif self._anim_type == "glow":
                pulse = 0.5 + 0.5 * math.sin(self._phase * 2.0 * math.pi)
                grad = QRadialGradient(cx, cy, 24.0 + pulse * 7.0)
                c_in = QColor(self._active_color)
                c_in.setAlpha(int(105 + pulse * 85))
                c_out = QColor(self._active_color)
                c_out.setAlpha(0)
                grad.setColorAt(0.0, c_in)
                grad.setColorAt(1.0, c_out)
                p.setPen(Qt.NoPen)
                p.setBrush(grad)
                p.drawRect(rect)

            elif self._anim_type == "mist":
                p.setPen(Qt.NoPen)
                for i, dx in enumerate((-14, -5, 5, 14)):
                    t = (self._phase + i * 0.25) % 1.0
                    dy = 4.0 + t * 20.0
                    c = QColor(self._active_color)
                    c.setAlpha(int(math.sin(t * math.pi) * 210))
                    p.setBrush(c)
                    p.drawEllipse(QRectF(cx + dx - 2.4, cy + dy - 2.4, 4.8, 4.8))

        # Vẽ icon chính
        pix = self._pix_on if self._active else self._pix_off
        p.save()
        if self._anim_type == "spin":
            p.translate(cx, cy)
            p.rotate(self._angle)
            p.drawPixmap(int(-pix.width() / 2), int(-pix.height() / 2), pix)
        elif self._anim_type == "mist" and self._active:
            bob = math.sin(self._phase * 2.0 * math.pi) * 1.4
            p.drawPixmap(
                int(cx - pix.width() / 2), int(cy - pix.height() / 2 - 2 + bob), pix
            )
        elif self._anim_type == "ripple" and self._active:
            bob = math.sin(self._phase * 2.0 * math.pi) * 1.0
            p.drawPixmap(
                int(cx - pix.width() / 2), int(cy - pix.height() / 2 + bob), pix
            )
        else:
            p.drawPixmap(
                int(cx - pix.width() / 2), int(cy - pix.height() / 2), pix
            )
        p.restore()


class DeviceCard(QFrame):
    """Thẻ kính mờ điều khiển thiết bị có icon hoạt hình khi bật."""

    device_toggled = pyqtSignal(str, bool)

    def __init__(
        self,
        device_id: str,
        name: str,
        icon_name: str,
        active_color: str,
        active_bg: str,
        anim_type: str = "glow",
        parent=None,
    ):
        super().__init__(parent)
        self.device_id = device_id
        self._active_color = active_color

        self.setObjectName("GlassCard")
        self.setAttribute(Qt.WA_StyledBackground, True)
        apply_shadow(self, blur=16, alpha=18, y_offset=3)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(10)

        # Ô icon có hoạt hình
        self.icon_badge = AnimatedDeviceIcon(
            icon_name, active_color, active_bg, anim_type=anim_type
        )
        lay.addWidget(self.icon_badge)

        # Tên + trạng thái
        text_box = QVBoxLayout()
        text_box.setSpacing(2)
        text_box.setAlignment(Qt.AlignVCenter)

        self.lbl_name = QLabel(name)
        self.lbl_name.setObjectName("DeviceName")
        self.lbl_state = QLabel("Tắt")
        self.lbl_state.setObjectName("DeviceState")
        self.lbl_ai_hint = QLabel("")
        self.lbl_ai_hint.setStyleSheet(
            "font-size: 8.8pt; color: #546e8a; background: transparent;"
        )

        text_box.addWidget(self.lbl_name)
        text_box.addWidget(self.lbl_state)
        text_box.addWidget(self.lbl_ai_hint)
        lay.addLayout(text_box, stretch=1)

        # Nút gạt
        self.switch = ToggleSwitch(
            checked=False, on_color=active_color, off_color="#b9cadb", width=56, height=30
        )
        self.switch.toggled.connect(self._on_toggled)
        lay.addWidget(self.switch)

        self._refresh_style(False)

    def _on_toggled(self, checked: bool):
        self._refresh_style(checked)
        self.device_toggled.emit(self.device_id, checked)

    def _refresh_style(self, checked: bool):
        self.icon_badge.set_active(checked)
        if checked:
            self.lbl_state.setText("Đang bật")
            self.lbl_state.setStyleSheet(
                f"color: {self._active_color}; font-weight: 800; font-size: 9.8pt; background: transparent;"
            )
        else:
            self.lbl_state.setText("Tắt")
            self.lbl_state.setStyleSheet(
                f"color: {COLORS['text_secondary']}; font-weight: 600; font-size: 9.8pt; background: transparent;"
            )

    def set_ai_suggestion(self, recommended_on: bool, reason: str, confidence: int = 0):
        current_on = self.switch.isChecked()
        tip = f"AI ({confidence}%): {reason}" if confidence else f"AI: {reason}"
        self.lbl_ai_hint.setToolTip(tip)
        self.setToolTip(tip)
        if recommended_on != current_on:
            if recommended_on:
                self.lbl_ai_hint.setText("✦ AI gợi ý: BẬT")
                self.lbl_ai_hint.setStyleSheet(
                    "font-size: 8.8pt; font-weight: 800; color: #15803d; background: transparent;"
                )
            else:
                self.lbl_ai_hint.setText("✦ AI gợi ý: TẮT")
                self.lbl_ai_hint.setStyleSheet(
                    "font-size: 8.8pt; font-weight: 800; color: #b45309; background: transparent;"
                )
        else:
            self.lbl_ai_hint.setText("✓ Hợp lý theo AI")
            self.lbl_ai_hint.setStyleSheet(
                "font-size: 8.8pt; font-weight: 600; color: #546e8a; background: transparent;"
            )


class SensorCard(QFrame):
    """Thẻ kính mờ hiển thị thông số có hiệu ứng nháy số & cảnh báo nhịp thở."""

    settings_clicked = pyqtSignal()

    def __init__(
        self,
        title: str,
        value: str,
        unit: str,
        meta_text: str,
        icon_name: str,
        color: str,
        soft_bg: str,
        meta_icon: str = "fa5s.clock",
        show_settings: bool = False,
        parent=None,
    ):
        super().__init__(parent)
        self._accent_color = QColor(color)
        self._base_text_color = QColor(COLORS["text_primary"])
        self._last_value = value
        self._is_alert = False
        self._flash_t = 0.0
        self._alert_phase = 0.0

        self.setObjectName("GlassCard")
        self.setAttribute(Qt.WA_StyledBackground, True)
        apply_shadow(self, blur=16, alpha=18, y_offset=3)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(10)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(54, 54)
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setStyleSheet(f"background-color: {soft_bg}; border-radius: 15px;")
        icon_lbl.setPixmap(qta.icon(icon_name, color=color).pixmap(28, 28))
        lay.addWidget(icon_lbl)

        info = QVBoxLayout()
        info.setSpacing(2)
        info.setAlignment(Qt.AlignVCenter)

        top_row = QHBoxLayout()
        lbl_title = QLabel(title)
        lbl_title.setObjectName("SensorTitle")
        top_row.addWidget(lbl_title)
        top_row.addStretch(1)

        if show_settings:
            from PyQt5.QtCore import QSize
            btn_cfg = QPushButton()
            btn_cfg.setObjectName("IconBtn")
            btn_cfg.setCursor(Qt.PointingHandCursor)
            btn_cfg.setIcon(qta.icon("fa5s.sliders-h", color=COLORS["text_secondary"]))
            btn_cfg.setIconSize(QSize(18, 18))
            btn_cfg.setToolTip("Cài đặt ngưỡng cảnh báo")
            btn_cfg.clicked.connect(self.settings_clicked.emit)
            top_row.addWidget(btn_cfg)

        info.addLayout(top_row)

        val_row = QHBoxLayout()
        val_row.setSpacing(4)
        self.lbl_value = QLabel(value)
        self.lbl_value.setObjectName("SensorValue")
        lbl_unit = QLabel(unit)
        lbl_unit.setObjectName("SensorUnit")
        lbl_unit.setAlignment(Qt.AlignBottom)
        lbl_unit.setContentsMargins(0, 0, 0, 4)
        val_row.addWidget(self.lbl_value)
        val_row.addWidget(lbl_unit)
        val_row.addStretch(1)
        info.addLayout(val_row)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(5)
        m_icon = QLabel()
        m_icon.setPixmap(qta.icon(meta_icon, color=COLORS["text_secondary"]).pixmap(14, 14))
        self.lbl_meta = QLabel(meta_text)
        self.lbl_meta.setObjectName("SensorMeta")
        meta_row.addWidget(m_icon)
        meta_row.addWidget(self.lbl_meta)
        meta_row.addStretch(1)
        info.addLayout(meta_row)

        lay.addLayout(info, stretch=1)

        # Timer nháy màu khi số liệu thay đổi
        self._flash_timer = QTimer(self)
        self._flash_timer.timeout.connect(self._tick_flash)

        # Timer nhịp thở đỏ khi cảnh báo
        self._alert_timer = QTimer(self)
        self._alert_timer.timeout.connect(self._tick_alert)

    def _lerp_color(self, c1: QColor, c2: QColor, t: float) -> QColor:
        return QColor(
            int(c1.red() + (c2.red() - c1.red()) * t),
            int(c1.green() + (c2.green() - c1.green()) * t),
            int(c1.blue() + (c2.blue() - c1.blue()) * t),
        )

    def _tick_flash(self):
        self._flash_t = max(0.0, self._flash_t - 0.08)
        if self._is_alert:
            self._flash_timer.stop()
            return
        if self._flash_t <= 0.0:
            self.lbl_value.setStyleSheet("")
            self._flash_timer.stop()
        else:
            c = self._lerp_color(self._base_text_color, self._accent_color, self._flash_t)
            self.lbl_value.setStyleSheet(
                f"color: {c.name()}; font-size: 21pt; font-weight: 800; background: transparent;"
            )

    def _tick_alert(self):
        self._alert_phase = (self._alert_phase + 0.1) % (2.0 * math.pi)
        pulse = 0.5 + 0.5 * math.sin(self._alert_phase)
        border_alpha = int(130 + pulse * 125)
        bg_alpha = int(205 + pulse * 30)
        self.setStyleSheet(
            f"QFrame#GlassCard {{ background-color: rgba(254, 242, 242, {bg_alpha}); "
            f"border: 1.8px solid rgba(239, 68, 68, {border_alpha}); border-radius: 16px; }}"
        )

    def set_value(self, value: str, meta_text: str = None):
        changed = value != self._last_value and self._last_value != "--"
        self._last_value = value
        self.lbl_value.setText(value)
        if meta_text is not None:
            self.lbl_meta.setText(meta_text)
        if changed and not self._is_alert:
            self._flash_t = 1.0
            if not self._flash_timer.isActive():
                self._flash_timer.start(35)

    def set_alert(self, is_alert: bool):
        if is_alert == self._is_alert:
            return
        self._is_alert = is_alert
        if is_alert:
            self._flash_timer.stop()
            self._alert_phase = 0.0
            self.lbl_value.setStyleSheet(
                "color: #dc2626; font-size: 21pt; font-weight: 800; background: transparent;"
            )
            self._alert_timer.start(45)
        else:
            self._alert_timer.stop()
            self.setStyleSheet("")
            self.lbl_value.setStyleSheet("")


class ForecastHourCard(QFrame):
    """Card dự báo AI cho từng giờ (+1h → +6h) có hiệu ứng highlight lướt sóng."""

    def __init__(self, step: int, parent=None):
        super().__init__(parent)
        self.setObjectName("ForecastCard")
        self.setAttribute(Qt.WA_StyledBackground, True)
        apply_shadow(self, blur=14, alpha=14, y_offset=2)

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 10, 14, 10)
        root.setSpacing(8)

        top = QHBoxLayout()
        top.setSpacing(6)
        self.lbl_time = QLabel("--:--")
        self.lbl_time.setObjectName("ForecastTime")
        self.lbl_date = QLabel("--/--")
        self.lbl_date.setObjectName("ForecastDate")
        self.lbl_pill = QLabel(f"+{step}h")
        self.lbl_pill.setObjectName("HourPill")
        self.lbl_pill.setAlignment(Qt.AlignCenter)

        top.addWidget(self.lbl_time)
        top.addWidget(self.lbl_date)
        top.addStretch(1)
        top.addWidget(self.lbl_pill)
        root.addLayout(top)

        bottom = QHBoxLayout()
        bottom.setSpacing(4)

        t_icon = QLabel()
        t_icon.setPixmap(
            qta.icon("fa5s.thermometer-half", color=COLORS["temp"]).pixmap(18, 18)
        )
        self.lbl_temp = QLabel("-- °C")
        self.lbl_temp.setObjectName("ForecastVal")

        h_icon = QLabel()
        h_icon.setPixmap(
            qta.icon("fa5s.tint", color=COLORS["humidity"]).pixmap(18, 18)
        )
        self.lbl_humi = QLabel("-- %")
        self.lbl_humi.setObjectName("ForecastVal")

        bottom.addWidget(t_icon)
        bottom.addWidget(self.lbl_temp)
        bottom.addStretch(1)
        bottom.addWidget(h_icon)
        bottom.addWidget(self.lbl_humi)
        root.addLayout(bottom)

        self._pulse_step = 0.0
        self._pulse_timer = QTimer(self)
        self._pulse_timer.timeout.connect(self._tick_pulse)

    def pulse_highlight(self):
        self._pulse_step = 0.0
        if not self._pulse_timer.isActive():
            self._pulse_timer.start(30)

    def _tick_pulse(self):
        self._pulse_step += 0.07
        if self._pulse_step >= 1.0:
            self._pulse_timer.stop()
            self.setStyleSheet("")
            return
        strength = math.sin(self._pulse_step * math.pi)
        bg_b = 255
        bg_r = int(255 - strength * 12)
        bg_g = int(255 - strength * 18)
        b_alpha = int(60 + strength * 180)
        self.setStyleSheet(
            f"QFrame#ForecastCard {{ background-color: rgb({bg_r}, {bg_g}, {bg_b}); "
            f"border: 1.5px solid rgba(124, 58, 237, {b_alpha}); border-radius: 14px; }}"
        )

    def set_forecast(self, time_str: str, date_str: str, temp: float, humi: float):
        self.lbl_time.setText(time_str)
        self.lbl_date.setText(date_str)
        self.lbl_temp.setText(f"{temp:.1f} °C")
        self.lbl_humi.setText(f"{humi:.1f} %")

    def clear_forecast(self):
        self.lbl_time.setText("--:--")
        self.lbl_date.setText("--/--")
        self.lbl_temp.setText("-- °C")
        self.lbl_humi.setText("-- %")


class SoilThresholdDialog(QDialog):
    """Hộp thoại chỉnh độ ẩm đất mô phỏng & ngưỡng tự động bật bơm tưới."""

    def __init__(self, current_pct: int, min_threshold_pct: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cài đặt ngưỡng tưới tiêu (Độ ẩm đất)")
        self.setFixedWidth(340)

        lay = QVBoxLayout(self)
        lay.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(10)

        self.spin_soil = QSpinBox()
        self.spin_soil.setRange(0, 100)
        self.spin_soil.setValue(current_pct)
        self.spin_soil.setSuffix(" %")

        self.spin_threshold = QSpinBox()
        self.spin_threshold.setRange(10, 90)
        self.spin_threshold.setValue(min_threshold_pct)
        self.spin_threshold.setSuffix(" %")

        form.addRow("Độ ẩm đất hiện tại:", self.spin_soil)
        form.addRow("Ngưỡng tự bật bơm:", self.spin_threshold)
        lay.addLayout(form)

        note = QLabel(
            "Khi độ ẩm đất giảm xuống dưới ngưỡng, thẻ sẽ cảnh báo đỏ "
            "và tự động bật Bơm tưới cây (mô phỏng)."
        )
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 8.5pt;")
        lay.addWidget(note)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def get_values(self) -> tuple:
        return self.spin_soil.value(), self.spin_threshold.value()
