import qtawesome as qta
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog,
    QWidget,
    QGroupBox,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QSlider,
    QCheckBox,
    QButtonGroup,
)

from theme import COLORS
from services.simulation import SCENARIOS, GreenhouseSimulator


class _SliderRow(QWidget):
    """Hàng điều chỉnh gồm nhãn + thanh kéo + giá trị số."""

    value_changed = pyqtSignal(float)

    def __init__(
        self,
        label: str,
        min_v: float,
        max_v: float,
        step: float,
        initial: float,
        unit: str,
        accent: str,
        parent=None,
    ):
        super().__init__(parent)
        self._step = step
        self._unit = unit

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 2, 0, 2)
        lay.setSpacing(10)

        lbl = QLabel(label)
        lbl.setFixedWidth(135)
        lbl.setStyleSheet(f"font-size: 9pt; font-weight: 600; color: {COLORS['text_primary']};")
        lay.addWidget(lbl)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setMinimum(int(round(min_v / step)))
        self.slider.setMaximum(int(round(max_v / step)))
        self.slider.setValue(int(round(initial / step)))
        self.slider.setCursor(Qt.PointingHandCursor)
        self.slider.setStyleSheet(
            f"""
            QSlider::groove:horizontal {{
                height: 6px; background: #e2e8f0; border-radius: 3px;
            }}
            QSlider::sub-page:horizontal {{
                background: {accent}; border-radius: 3px;
            }}
            QSlider::handle:horizontal {{
                background: #ffffff; border: 2px solid {accent};
                width: 14px; margin: -5px 0; border-radius: 8px;
            }}
            """
        )
        lay.addWidget(self.slider, stretch=1)

        self.lbl_val = QLabel()
        self.lbl_val.setFixedWidth(74)
        self.lbl_val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.lbl_val.setStyleSheet(
            f"font-size: 9.2pt; font-weight: 700; color: {accent};"
        )
        lay.addWidget(self.lbl_val)

        self.slider.valueChanged.connect(self._on_slide)
        self._update_label(initial)

    def _on_slide(self, raw: int):
        val = raw * self._step
        self._update_label(val)
        self.value_changed.emit(val)

    def _update_label(self, val: float):
        if self._step < 1:
            self.lbl_val.setText(f"{val:.1f} {self._unit}")
        else:
            self.lbl_val.setText(f"{int(round(val))} {self._unit}")

    def set_value_silent(self, val: float):
        self.slider.blockSignals(True)
        self.slider.setValue(int(round(val / self._step)))
        self._update_label(val)
        self.slider.blockSignals(False)


class SimulationControlDialog(QDialog):
    """Bảng điều chỉnh điều kiện mô phỏng theo thời gian thực (không khóa cửa sổ chính)."""

    conditions_changed = pyqtSignal()
    scenario_requested = pyqtSignal(str)
    reset_requested = pyqtSignal()
    pause_toggled = pyqtSignal(bool)
    speed_changed = pyqtSignal(int)
    auto_ai_toggled = pyqtSignal(bool)

    def __init__(self, simulator: GreenhouseSimulator, parent=None):
        super().__init__(parent)
        self.sim = simulator
        self.setWindowTitle("Điều chỉnh điều kiện mô phỏng — SmartGreenhouse")
        self.setModal(False)
        self.setMinimumWidth(470)
        self.setStyleSheet(
            f"""
            QDialog {{
                background-color: #f8fbff;
                font-family: "Segoe UI";
            }}
            QGroupBox {{
                background-color: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
                margin-top: 10px;
                padding: 10px 12px 10px 12px;
                font-size: 9pt;
                font-weight: 700;
                color: {COLORS['primary']};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 5px;
            }}
            QPushButton#ScenarioBtn {{
                background-color: #f1f5f9;
                color: {COLORS['text_primary']};
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 6px 10px;
                font-size: 8.5pt;
                font-weight: 600;
            }}
            QPushButton#ScenarioBtn:hover {{
                background-color: {COLORS['primary_soft']};
                border-color: #93c5fd;
                color: {COLORS['primary']};
            }}
            QPushButton#SpeedBtn {{
                background-color: #f1f5f9;
                color: {COLORS['text_secondary']};
                border: 1px solid #e2e8f0;
                border-radius: 7px;
                padding: 4px 10px;
                font-size: 8.5pt;
                font-weight: 700;
            }}
            QPushButton#SpeedBtn:checked {{
                background-color: {COLORS['primary']};
                color: #ffffff;
                border-color: {COLORS['primary']};
            }}
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # ----- 1. Kịch bản nhanh -----
        grp_sc = QGroupBox("Kịch bản thời tiết mẫu")
        sc_lay = QHBoxLayout(grp_sc)
        sc_lay.setSpacing(6)
        for key, sc in SCENARIOS.items():
            btn = QPushButton(sc["label"])
            btn.setObjectName("ScenarioBtn")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _=False, k=key: self.scenario_requested.emit(k))
            sc_lay.addWidget(btn)
        root.addWidget(grp_sc)

        # ----- 2. Điều kiện môi trường -----
        grp_env = QGroupBox("Điều kiện môi trường mô phỏng (kéo để chỉnh trực tiếp)")
        env_lay = QVBoxLayout(grp_env)
        env_lay.setSpacing(6)
        st = self.sim.state

        self.sl_temp = _SliderRow(
            "Nhiệt độ ngoài", 12, 46, 0.5, st.ambient_temp, "°C", COLORS["temp"]
        )
        self.sl_humi = _SliderRow(
            "Độ ẩm không khí", 15, 98, 1.0, st.ambient_humi, "%", COLORS["humidity"]
        )
        self.sl_soil = _SliderRow(
            "Độ ẩm đất", 0, 100, 1.0, st.soil_pct, "%", COLORS["soil"]
        )
        self.sl_light = _SliderRow(
            "Ánh sáng tự nhiên", 0, 1600, 10.0, st.ambient_light, "lux", COLORS["light"]
        )

        self.sl_temp.value_changed.connect(
            lambda v: self._update_condition(ambient_temp=v)
        )
        self.sl_humi.value_changed.connect(
            lambda v: self._update_condition(ambient_humi=v)
        )
        self.sl_soil.value_changed.connect(
            lambda v: self._update_condition(soil_pct=v)
        )
        self.sl_light.value_changed.connect(
            lambda v: self._update_condition(ambient_light=v)
        )

        for w in (self.sl_temp, self.sl_humi, self.sl_soil, self.sl_light):
            env_lay.addWidget(w)
        root.addWidget(grp_env)

        # ----- 3. Ngưỡng mục tiêu cho AI gợi ý -----
        grp_th = QGroupBox("Ngưỡng mục tiêu (dùng cho AI gợi ý bật/tắt)")
        th_lay = QVBoxLayout(grp_th)
        th_lay.setSpacing(6)

        self.th_temp = _SliderRow(
            "Nhiệt độ tối đa", 20, 40, 0.5, st.target_temp_max, "°C", COLORS["temp"]
        )
        self.th_humi = _SliderRow(
            "Độ ẩm tối thiểu", 30, 85, 1.0, st.target_humi_min, "%", COLORS["humidity"]
        )
        self.th_soil = _SliderRow(
            "Độ ẩm đất tối thiểu", 15, 80, 1.0, st.target_soil_min, "%", COLORS["soil"]
        )
        self.th_light = _SliderRow(
            "Ánh sáng tối thiểu", 50, 1000, 10.0, st.target_light_min, "lux", COLORS["light"]
        )

        self.th_temp.value_changed.connect(
            lambda v: self._update_threshold(target_temp_max=v)
        )
        self.th_humi.value_changed.connect(
            lambda v: self._update_threshold(target_humi_min=v)
        )
        self.th_soil.value_changed.connect(
            lambda v: self._update_threshold(target_soil_min=v)
        )
        self.th_light.value_changed.connect(
            lambda v: self._update_threshold(target_light_min=v)
        )

        for w in (self.th_temp, self.th_humi, self.th_soil, self.th_light):
            th_lay.addWidget(w)
        root.addWidget(grp_th)

        # ----- 4. Điều khiển chạy & AI tự động -----
        grp_ctrl = QGroupBox("Điều khiển mô phỏng & Tự động AI")
        ctrl_grid = QGridLayout(grp_ctrl)
        ctrl_grid.setSpacing(8)

        lbl_spd = QLabel("Tốc độ:")
        lbl_spd.setStyleSheet(f"font-size: 9pt; font-weight: 600; color: {COLORS['text_primary']};")
        ctrl_grid.addWidget(lbl_spd, 0, 0)

        spd_row = QHBoxLayout()
        spd_row.setSpacing(4)
        self.spd_group = QButtonGroup(self)
        self.spd_group.setExclusive(True)
        for spd in (1, 2, 5):
            b = QPushButton(f"{spd}x")
            b.setObjectName("SpeedBtn")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            if spd == st.speed:
                b.setChecked(True)
            b.clicked.connect(lambda _=False, s=spd: self.speed_changed.emit(s))
            self.spd_group.addButton(b)
            spd_row.addWidget(b)
        ctrl_grid.addLayout(spd_row, 0, 1)

        self.btn_pause = QPushButton(" Tạm dừng")
        self.btn_pause.setObjectName("ScenarioBtn")
        self.btn_pause.setCheckable(True)
        self.btn_pause.setIcon(qta.icon("fa5s.pause", color=COLORS["text_primary"]))
        self.btn_pause.setCursor(Qt.PointingHandCursor)
        self.btn_pause.toggled.connect(self._on_pause_toggled)
        ctrl_grid.addWidget(self.btn_pause, 0, 2)

        btn_reset = QPushButton(" Đặt lại")
        btn_reset.setObjectName("ScenarioBtn")
        btn_reset.setIcon(qta.icon("fa5s.undo", color=COLORS["text_primary"]))
        btn_reset.setCursor(Qt.PointingHandCursor)
        btn_reset.clicked.connect(self.reset_requested.emit)
        ctrl_grid.addWidget(btn_reset, 0, 3)

        self.chk_auto_ai = QCheckBox(
            "Tự động bật/tắt 4 thiết bị theo gợi ý của AI"
        )
        self.chk_auto_ai.setChecked(st.auto_apply_ai)
        self.chk_auto_ai.setStyleSheet(
            f"font-size: 9pt; font-weight: 700; color: {COLORS['ai']};"
        )
        self.chk_auto_ai.toggled.connect(self.auto_ai_toggled.emit)
        ctrl_grid.addWidget(self.chk_auto_ai, 1, 0, 1, 4)

        root.addWidget(grp_ctrl)

        hint = QLabel(
            "Gợi ý: Bạn có thể kéo cửa sổ này sang một bên để vừa chỉnh điều kiện "
            "vừa xem giao diện chính & AI gợi ý phản hồi trực tiếp."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 8.2pt;")
        root.addWidget(hint)

    def _update_condition(self, **kwargs):
        self.sim.set_conditions(**kwargs)
        self.conditions_changed.emit()

    def _update_threshold(self, **kwargs):
        self.sim.set_thresholds(**kwargs)
        self.conditions_changed.emit()

    def _on_pause_toggled(self, paused: bool):
        if paused:
            self.btn_pause.setText(" Tiếp tục")
            self.btn_pause.setIcon(qta.icon("fa5s.play", color=COLORS["primary"]))
        else:
            self.btn_pause.setText(" Tạm dừng")
            self.btn_pause.setIcon(qta.icon("fa5s.pause", color=COLORS["text_primary"]))
        self.pause_toggled.emit(paused)

    def sync_from_simulator(self):
        """Đồng bộ thanh kéo khi bấm kịch bản mẫu hoặc khi đất thay đổi theo bơm."""
        st = self.sim.state
        self.sl_temp.set_value_silent(st.ambient_temp)
        self.sl_humi.set_value_silent(st.ambient_humi)
        self.sl_soil.set_value_silent(st.soil_pct)
        self.sl_light.set_value_silent(st.ambient_light)
        self.th_temp.set_value_silent(st.target_temp_max)
        self.th_humi.set_value_silent(st.target_humi_min)
        self.th_soil.set_value_silent(st.target_soil_min)
        self.th_light.set_value_silent(st.target_light_min)
        self.chk_auto_ai.blockSignals(True)
        self.chk_auto_ai.setChecked(st.auto_apply_ai)
        self.chk_auto_ai.blockSignals(False)
