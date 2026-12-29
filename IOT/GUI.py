import random
import sys
from datetime import datetime
import qtawesome as qta
from PyQt5.QtCore import Qt, QSize, QTimer, QDate, QDateTime, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QIcon, QPixmap, QPainter, QTransform
from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QDateEdit,
    QHBoxLayout,
    QVBoxLayout,
    QGridLayout,
    QButtonGroup,
    QCheckBox,
)

from theme import APP_QSS, COLORS, LOGO_PATH, BACKGROUND, apply_shadow
from widgets.cards import (
    ImagePanel,
    LivePulseDot,
    DeviceCard,
    SensorCard,
    ForecastHourCard,
    SoilThresholdDialog,
)
from widgets.chart import WeatherChartCard
from widgets.switch import ToggleSwitch
from widgets.simulation_dialog import SimulationControlDialog
from services.weather import WeatherWorker
from services.AI import AIWorker, recommend_devices
from services.simulation import GreenhouseSimulator


class SmartHomeWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(
            "SmartGreenhouse | HCM-UTE | Giám sát nhà kính nông nghiệp thông minh"
        )
        self.resize(1420, 880)
        self.setMinimumSize(1180, 740)

        root = QWidget()
        root.setObjectName("RootWidget")
        self.setCentralWidget(root)

        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(16, 14, 16, 10)
        main_layout.setSpacing(12)

        self._weather_data = None
        self._weather_worker = None
        self._ai_result = None
        self._ai_worker = None
        self.sim = GreenhouseSimulator()
        self._sim_mode = False
        self._sim_dialog = None
        self._last_ai_recs = {}
        self._applying_ai = False
        self._soil_pct = int(self.sim.state.soil_pct)
        self._soil_threshold = int(self.sim.state.target_soil_min)
        self._light_lux = int(self.sim.state.ambient_light)
        self._refresh_angle = 0
        self._refresh_spin_timer = QTimer(self)
        self._refresh_spin_timer.timeout.connect(self._spin_refresh_icon)

        # 4 vùng chính từ trên xuống dưới
        main_layout.addWidget(self._build_header())
        main_layout.addLayout(self._build_body(), stretch=1)
        main_layout.addWidget(self._build_forecast_section())
        main_layout.addLayout(self._build_footer())

        # Hiệu ứng fade-in mượt khi mở cửa sổ
        self.setWindowOpacity(0.0)
        self._fade_anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade_anim.setDuration(360)
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._fade_anim.start()

        # Đồng hồ realtime (1 giây/lần)
        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self._update_clock)
        self.clock_timer.start(1000)
        self._update_clock()

        # Mô phỏng vật lý nhà kính vòng kín & cập nhật gợi ý AI mỗi 1.5 giây
        self.sensor_sim_timer = QTimer(self)
        self.sensor_sim_timer.timeout.connect(self._tick_greenhouse_sensors)
        self.sensor_sim_timer.start(1500)
        self._update_greenhouse_ui()
        self._update_ai_recommendations()

        # Tự đồng bộ Open-Meteo mỗi 10 phút
        self.sync_timer = QTimer(self)
        self.sync_timer.timeout.connect(self._fetch_weather_async)
        self.sync_timer.start(10 * 60 * 1000)

        # Tải dữ liệu thật ngay khi mở app
        self._fetch_weather_async()

    # ---------- 1. HEADER ----------
    def _build_header(self) -> QFrame:
        header = QFrame()
        header.setObjectName("HeaderCard")
        header.setFixedHeight(98)
        apply_shadow(header)

        layout = QHBoxLayout(header)
        layout.setContentsMargins(20, 12, 20, 12)
        layout.setSpacing(16)

        # Logo HCM-UTE
        logo = QLabel()
        logo.setFixedHeight(58)
        logo.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        if LOGO_PATH.exists():
            pix = QPixmap(str(LOGO_PATH))
            logo.setPixmap(pix.scaledToHeight(56, Qt.SmoothTransformation))
        else:
            logo.setText("HCM-UTE")
            logo.setStyleSheet(
                f"font-weight:700; color:{COLORS['primary']}; font-size:14pt;"
            )
        layout.addWidget(logo)

        # Vạch ngăn dọc
        divider = QFrame()
        divider.setObjectName("VDivider")
        divider.setFixedHeight(52)
        layout.addWidget(divider)

        # Tiêu đề 2 dòng
        title = QLabel(
            "Hệ thống giám sát nhà kính nông nghiệp\n"
            "và điều khiển tưới tiêu tích hợp AI dự báo"
        )
        title.setObjectName("TitleLabel")
        layout.addWidget(title)

        layout.addStretch(1)

        # Cụm đồng hồ realtime
        clock_box = QVBoxLayout()
        clock_box.setSpacing(2)
        clock_box.setAlignment(Qt.AlignVCenter)
        self.lbl_time = QLabel("--:--:--")
        self.lbl_time.setObjectName("ClockLabel")
        self.lbl_time.setAlignment(Qt.AlignRight)
        self.lbl_date = QLabel("--/--/----")
        self.lbl_date.setObjectName("SubText")
        self.lbl_date.setAlignment(Qt.AlignRight)
        clock_box.addWidget(self.lbl_time)
        clock_box.addWidget(self.lbl_date)
        layout.addLayout(clock_box)

        # Cụm vị trí + badge Đang trực tiếp
        loc_box = QVBoxLayout()
        loc_box.setSpacing(4)
        loc_box.setAlignment(Qt.AlignVCenter)

        loc_row = QHBoxLayout()
        loc_row.setSpacing(4)
        pin_icon = QLabel()
        pin_icon.setPixmap(
            qta.icon("fa5s.map-marker-alt", color=COLORS["text_secondary"]).pixmap(16, 16)
        )
        lbl_loc = QLabel("TP. Hồ Chí Minh")
        lbl_loc.setObjectName("LocationLabel")
        loc_row.addWidget(pin_icon)
        loc_row.addWidget(lbl_loc)
        loc_box.addLayout(loc_row)

        self.live_pill = QFrame()
        self.live_pill.setObjectName("LiveBadge")
        live_pill_lay = QHBoxLayout(self.live_pill)
        live_pill_lay.setContentsMargins(8, 2, 10, 2)
        live_pill_lay.setSpacing(4)
        self.live_dot = LivePulseDot()
        self.lbl_live = QLabel("Đang trực tiếp")
        self.lbl_live.setStyleSheet(
            f"color: {COLORS['live_text']}; font-size: 9.3pt; font-weight: 800; background: transparent;"
        )
        live_pill_lay.addWidget(self.live_dot)
        live_pill_lay.addWidget(self.lbl_live)
        loc_box.addWidget(self.live_pill)
        layout.addLayout(loc_box)

        # Ô chọn ngày
        self.date_edit = QDateEdit(QDate.currentDate())
        self.date_edit.setObjectName("DatePicker")
        self.date_edit.setDisplayFormat("dd/MM/yyyy")
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setFixedHeight(40)
        self.date_edit.dateChanged.connect(self._on_date_changed)
        layout.addWidget(self.date_edit)

        # Nút "Bây giờ"
        self.btn_now = QPushButton("Bây giờ  ▾")
        self.btn_now.setObjectName("NowButton")
        self.btn_now.setCursor(Qt.PointingHandCursor)
        self.btn_now.setFixedHeight(40)
        self.btn_now.clicked.connect(self._go_to_today)
        layout.addWidget(self.btn_now)

        return header

    # ---------- 2. NỘI DUNG CHÍNH ----------
    def _build_body(self) -> QHBoxLayout:
        body = QHBoxLayout()
        body.setSpacing(14)

        # Cột trái (hoàn thiện ở Bước 3)
        left = self._build_left_panel()

        # Cột phải (hoàn thiện ở Bước 4)
        right = self._build_right_panel()

        body.addWidget(left, stretch=44)
        body.addWidget(right, stretch=56)
        return body

    def _build_left_panel(self) -> QWidget:
        wrapper = QWidget()
        vlay = QVBoxLayout(wrapper)
        vlay.setContentsMargins(0, 0, 0, 0)
        vlay.setSpacing(8)

        # Dòng tiêu đề 2 cột
        header_row = QHBoxLayout()
        header_row.setContentsMargins(6, 0, 6, 0)

        h1_icon = QLabel()
        h1_icon.setPixmap(
            qta.icon("fa5s.th-large", color=COLORS["primary"]).pixmap(18, 18)
        )
        h1 = QLabel("ĐIỀU KHIỂN THIẾT BỊ")
        h1.setObjectName("SectionTitle")

        h2_icon = QLabel()
        h2_icon.setPixmap(
            qta.icon("fa5s.wave-square", color=COLORS["accent"]).pixmap(18, 18)
        )
        h2 = QLabel("THÔNG SỐ MÔI TRƯỜNG")
        h2.setObjectName("SectionTitle")

        header_row.addWidget(h1_icon)
        header_row.addSpacing(5)
        header_row.addWidget(h1)
        header_row.addStretch(1)
        header_row.addWidget(h2_icon)
        header_row.addSpacing(5)
        header_row.addWidget(h2)
        header_row.addStretch(1)
        vlay.addLayout(header_row)

        # Khung vẽ ảnh nền + 8 thẻ kính mờ (4 thiết bị x 4 thông số)
        bg_panel = ImagePanel(BACKGROUND, overlay_alpha=75)
        apply_shadow(bg_panel, blur=24, alpha=28, y_offset=6)

        grid = QGridLayout(bg_panel)
        grid.setContentsMargins(12, 12, 12, 12)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)

        # 4 thiết bị điều khiển nhà kính (cột 0) — kèm hiệu ứng hoạt hình riêng
        self.card_pump = DeviceCard(
            "pump", "Bơm tưới cây", "fa5s.faucet",
            COLORS["primary"], COLORS["primary_soft"], anim_type="ripple",
        )
        self.card_mist = DeviceCard(
            "mist", "Phun sương", "fa5s.cloud-rain",
            COLORS["mist"], COLORS["mist_soft"], anim_type="mist",
        )
        self.card_fan = DeviceCard(
            "fan", "Quạt thông gió", "fa5s.fan",
            COLORS["gas"], COLORS["gas_soft"], anim_type="spin",
        )
        self.card_grow_light = DeviceCard(
            "grow_light", "Đèn quang hợp", "fa5s.lightbulb",
            COLORS["light"], COLORS["light_soft"], anim_type="glow",
        )

        for card in (self.card_pump, self.card_mist, self.card_fan, self.card_grow_light):
            card.device_toggled.connect(self._on_device_toggled)

        # 4 thông số môi trường (cột 1)
        self.card_temp = SensorCard(
            "Nhiệt độ", "--", "°C", "Đang tải Open-Meteo...",
            "fa5s.thermometer-half", COLORS["temp"], COLORS["temp_soft"],
        )
        self.card_humi = SensorCard(
            "Độ ẩm không khí", "--", "%", "Đang tải Open-Meteo...",
            "fa5s.tint", COLORS["humidity"], COLORS["humidity_soft"],
        )
        self.card_soil = SensorCard(
            "Độ ẩm đất", str(self._soil_pct), "%",
            f"Mô phỏng (ngưỡng {self._soil_threshold}%)",
            "fa5s.seedling", COLORS["soil"], COLORS["soil_soft"],
            meta_icon="fa5s.flask", show_settings=True,
        )
        self.card_soil.settings_clicked.connect(self._open_soil_settings)

        self.card_light = SensorCard(
            "Ánh sáng", str(self._light_lux), "lux", "Dữ liệu mô phỏng",
            "fa5s.sun", COLORS["light"], COLORS["light_soft"],
            meta_icon="fa5s.flask",
        )

        grid.addWidget(self.card_pump, 0, 0)
        grid.addWidget(self.card_mist, 1, 0)
        grid.addWidget(self.card_fan, 2, 0)
        grid.addWidget(self.card_grow_light, 3, 0)

        grid.addWidget(self.card_temp, 0, 1)
        grid.addWidget(self.card_humi, 1, 1)
        grid.addWidget(self.card_soil, 2, 1)
        grid.addWidget(self.card_light, 3, 1)

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        for r in range(4):
            grid.setRowStretch(r, 1)

        vlay.addWidget(bg_panel, stretch=1)
        return wrapper

    # ---------- 2B. CỘT PHẢI: TOOLBAR + 2 BIỂU ĐỒ ----------
    def _build_right_panel(self) -> QWidget:
        wrapper = QWidget()
        vlay = QVBoxLayout(wrapper)
        vlay.setContentsMargins(0, 0, 0, 0)
        vlay.setSpacing(10)

        # Thanh công cụ phía trên
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        self.btn_refresh = QPushButton(" Làm mới")
        self.btn_refresh.setObjectName("RefreshBtn")
        self.btn_refresh.setCursor(Qt.PointingHandCursor)
        self._refresh_pix_base = qta.icon("fa5s.sync-alt", color="#15803d").pixmap(16, 16)
        self.btn_refresh.setIcon(qta.icon("fa5s.sync-alt", color="#15803d"))
        self.btn_refresh.setIconSize(QSize(16, 16))
        self.btn_refresh.clicked.connect(self._fetch_weather_async)
        toolbar.addWidget(self.btn_refresh)

        # Nút bật/tắt chế độ mô phỏng & nút mở bảng điều chỉnh điều kiện
        self.btn_sim_mode = QPushButton(" Mô phỏng")
        self.btn_sim_mode.setObjectName("SimToggleBtn")
        self.btn_sim_mode.setCheckable(True)
        self.btn_sim_mode.setCursor(Qt.PointingHandCursor)
        self.btn_sim_mode.setIcon(qta.icon("fa5s.vial", color=COLORS["text_secondary"]))
        self.btn_sim_mode.setIconSize(QSize(15, 15))
        self.btn_sim_mode.toggled.connect(self._on_sim_mode_toggled)
        toolbar.addWidget(self.btn_sim_mode)

        self.btn_sim_cfg = QPushButton(" Điều chỉnh")
        self.btn_sim_cfg.setObjectName("SimConfigBtn")
        self.btn_sim_cfg.setCursor(Qt.PointingHandCursor)
        self.btn_sim_cfg.setIcon(qta.icon("fa5s.sliders-h", color=COLORS["primary"]))
        self.btn_sim_cfg.setIconSize(QSize(15, 15))
        self.btn_sim_cfg.clicked.connect(self._open_sim_dialog)
        toolbar.addWidget(self.btn_sim_cfg)

        toolbar.addStretch(1)

        # Segmented control chọn khoảng thời gian
        seg_bar = QFrame()
        seg_bar.setObjectName("SegmentBar")
        seg_lay = QHBoxLayout(seg_bar)
        seg_lay.setContentsMargins(4, 3, 4, 3)
        seg_lay.setSpacing(2)

        self.range_group = QButtonGroup(self)
        self.range_group.setExclusive(True)
        self._current_range = "Trong ngày"

        for name in ("Trong ngày", "6h", "12h", "24h", "7 ngày"):
            btn = QPushButton(name)
            btn.setObjectName("SegmentBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            if name == "Trong ngày":
                btn.setChecked(True)
            self.range_group.addButton(btn)
            seg_lay.addWidget(btn)

        self.range_group.buttonClicked.connect(self._on_range_changed)
        toolbar.addWidget(seg_bar)

        # Nút mở rộng toàn màn hình
        self.btn_expand = QPushButton()
        self.btn_expand.setObjectName("IconBtn")
        self.btn_expand.setCursor(Qt.PointingHandCursor)
        self.btn_expand.setIcon(
            qta.icon("fa5s.expand", color=COLORS["text_secondary"])
        )
        self.btn_expand.setIconSize(QSize(18, 18))
        self.btn_expand.setToolTip("Toàn màn hình")
        self.btn_expand.clicked.connect(self._toggle_fullscreen)
        toolbar.addWidget(self.btn_expand)

        # Toggle "Dự báo AI"
        lbl_ai = QLabel("Dự báo AI")
        lbl_ai.setStyleSheet(
            f"font-size: 9.8pt; font-weight: 800; color: {COLORS['primary']}; background: transparent;"
        )
        self.switch_ai = ToggleSwitch(
            checked=True, on_color="#10b981", off_color="#b9cadb", width=50, height=27
        )
        self.switch_ai.toggled.connect(self._render_charts)
        toolbar.addWidget(lbl_ai)
        toolbar.addWidget(self.switch_ai)

        vlay.addLayout(toolbar)

        # 2 biểu đồ Nhiệt độ & Độ ẩm
        self.chart_temp = WeatherChartCard(
            "Biến thiên nhiệt độ (°C)", COLORS["temp"]
        )
        self.chart_humi = WeatherChartCard(
            "Biến thiên độ ẩm (%)", COLORS["humidity"], y_bounds=(0, 100)
        )
        vlay.addWidget(self.chart_temp, stretch=1)
        vlay.addWidget(self.chart_humi, stretch=1)

        return wrapper

    # ---------- 3. DỰ BÁO AI 6 GIỜ TIẾP THEO ----------
    def _build_forecast_section(self) -> QWidget:
        wrapper = QWidget()
        lay = QVBoxLayout(wrapper)
        lay.setContentsMargins(2, 2, 2, 2)
        lay.setSpacing(6)

        # Dòng tiêu đề
        title_row = QHBoxLayout()
        title_row.setSpacing(6)
        magic = QLabel()
        magic.setPixmap(
            qta.icon("fa5s.magic", color=COLORS["ai"]).pixmap(18, 18)
        )
        lbl_title = QLabel("DỰ BÁO AI TRONG 6 GIỜ TIẾP THEO")
        lbl_title.setObjectName("SectionTitle")
        title_row.addWidget(magic)
        title_row.addWidget(lbl_title)
        title_row.addStretch(1)
        lay.addLayout(title_row)

        # Dòng thông số mô hình AI
        meta_row = QHBoxLayout()
        meta_row.setSpacing(10)

        lbl_model = QLabel("Random Forest")
        lbl_model.setStyleSheet(
            f"font-size: 10.2pt; font-weight: 800; color: {COLORS['text_primary']}; background: transparent;"
        )
        self.lbl_ai_status = QLabel("Đang chờ...")
        self.lbl_ai_status.setObjectName("AiBusyBadge")

        self.lbl_ai_meta = QLabel(
            "Mốc dự báo --/--/---- • --:--   •   "
            "MAE nhiệt độ -- °C   •   MAE độ ẩm -- điểm %"
        )
        self.lbl_ai_meta.setObjectName("AiMetaText")

        meta_row.addWidget(lbl_model)
        meta_row.addWidget(self.lbl_ai_status)
        meta_row.addWidget(self.lbl_ai_meta)
        meta_row.addStretch(1)
        lay.addLayout(meta_row)

        # Hàng 6 card (+1h → +6h)
        cards_row = QHBoxLayout()
        cards_row.setSpacing(10)
        self.forecast_cards = []
        for step in range(1, 7):
            card = ForecastHourCard(step)
            self.forecast_cards.append(card)
            cards_row.addWidget(card, stretch=1)
        lay.addLayout(cards_row)

        # Thanh gợi ý bật/tắt thiết bị từ AI
        suggest_bar = QFrame()
        suggest_bar.setObjectName("AiSuggestBar")
        s_lay = QHBoxLayout(suggest_bar)
        s_lay.setContentsMargins(12, 6, 12, 6)
        s_lay.setSpacing(8)

        bot_icon = QLabel()
        bot_icon.setPixmap(qta.icon("fa5s.robot", color=COLORS["ai"]).pixmap(16, 16))
        lbl_bot = QLabel("AI gợi ý thiết bị:")
        lbl_bot.setStyleSheet(
            f"font-size: 9.6pt; font-weight: 800; color: {COLORS['ai']}; background: transparent;"
        )
        s_lay.addWidget(bot_icon)
        s_lay.addWidget(lbl_bot)

        self._ai_chips = {}
        for dev_id, short_name in (
            ("pump", "Bơm"),
            ("mist", "Phun sương"),
            ("fan", "Quạt"),
            ("grow_light", "Đèn"),
        ):
            chip = QLabel(f"{short_name}: --")
            chip.setStyleSheet(
                "background: #ffffff; border: 1.2px solid #d6e4f2; border-radius: 9px; "
                "padding: 3px 10px; font-size: 9pt; font-weight: 700; color: #475569;"
            )
            self._ai_chips[dev_id] = (short_name, chip)
            s_lay.addWidget(chip)

        s_lay.addStretch(1)

        self.chk_auto_ai_main = QCheckBox("Tự động AI")
        self.chk_auto_ai_main.setCursor(Qt.PointingHandCursor)
        self.chk_auto_ai_main.setStyleSheet(
            f"font-size: 9.3pt; font-weight: 700; color: {COLORS['text_primary']}; background: transparent;"
        )
        self.chk_auto_ai_main.toggled.connect(self._on_auto_ai_toggled)
        s_lay.addWidget(self.chk_auto_ai_main)

        self.btn_apply_ai = QPushButton(" Áp dụng gợi ý AI")
        self.btn_apply_ai.setObjectName("ApplyAiBtn")
        self.btn_apply_ai.setCursor(Qt.PointingHandCursor)
        self.btn_apply_ai.setIcon(qta.icon("fa5s.bolt", color="#ffffff"))
        self.btn_apply_ai.setIconSize(QSize(13, 13))
        self.btn_apply_ai.clicked.connect(self._apply_ai_recommendations)
        s_lay.addWidget(self.btn_apply_ai)

        lay.addWidget(suggest_bar)

        return wrapper

    # ---------- 4. FOOTER ----------
    def _build_footer(self) -> QHBoxLayout:
        footer = QHBoxLayout()
        footer.setContentsMargins(4, 0, 4, 0)

        cloud = QLabel()
        cloud.setPixmap(
            qta.icon("fa5s.cloud", color=COLORS["text_secondary"]).pixmap(16, 16)
        )
        self.lbl_sync = QLabel(
            "Open-Meteo  •  Đồng bộ --/--/---- --:--:--  •  "
            "Tự cập nhật 10 phút/lần  •  Giờ Việt Nam (UTC+7)"
        )
        self.lbl_sync.setObjectName("FooterText")

        cog = QLabel()
        cog.setPixmap(
            qta.icon("fa5s.cog", color=COLORS["text_secondary"]).pixmap(16, 16)
        )
        btn_mode = QPushButton("Thiết bị mô phỏng (bấm để chỉnh)")
        btn_mode.setObjectName("FooterSimBtn")
        btn_mode.setCursor(Qt.PointingHandCursor)
        btn_mode.clicked.connect(self._open_sim_dialog)

        footer.addWidget(cloud)
        footer.addSpacing(4)
        footer.addWidget(self.lbl_sync)
        footer.addStretch(1)
        footer.addWidget(cog)
        footer.addSpacing(4)
        footer.addWidget(btn_mode)
        return footer

    # ---------- LOGIC ----------
    def _update_clock(self):
        now = QDateTime.currentDateTime()
        self.lbl_time.setText(now.toString("HH:mm:ss"))
        self.lbl_date.setText(now.toString("dd/MM/yyyy"))

    def _go_to_today(self):
        today = QDate.currentDate()
        if self.date_edit.date() != today:
            self.date_edit.setDate(today)
        else:
            self._fetch_weather_async()

    def _on_date_changed(self, qdate: QDate):
        self._fetch_weather_async()

    def _on_device_toggled(self, device_id: str, state: bool):
        print(f"[Nhà kính] {device_id} -> {'BẬT' if state else 'TẮT'}")
        if device_id == "grow_light":
            self._update_greenhouse_ui()
        if not self._applying_ai:
            self._update_ai_recommendations()

    def _on_range_changed(self, btn: QPushButton):
        self._current_range = btn.text()
        self._render_charts()
        self._update_ai_recommendations()

    def _toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
            self.btn_expand.setIcon(
                qta.icon("fa5s.expand", color=COLORS["text_secondary"])
            )
            self.btn_expand.setToolTip("Toàn màn hình")
        else:
            self.showFullScreen()
            self.btn_expand.setIcon(
                qta.icon("fa5s.compress", color=COLORS["text_secondary"])
            )
            self.btn_expand.setToolTip("Thoát toàn màn hình")

    # ---------- MÔ PHỎNG VẬT LÝ NHÀ KÍNH & GỢI Ý AI ----------
    def _get_devices_state(self) -> dict:
        return {
            "pump": self.card_pump.switch.isChecked(),
            "mist": self.card_mist.switch.isChecked(),
            "fan": self.card_fan.switch.isChecked(),
            "grow_light": self.card_grow_light.switch.isChecked(),
        }

    def _on_sim_mode_toggled(self, enabled: bool):
        self._sim_mode = enabled
        self.btn_sim_mode.setIcon(
            qta.icon("fa5s.vial", color="#ffffff" if enabled else COLORS["text_secondary"])
        )
        if enabled:
            self.lbl_live.setText("Chế độ mô phỏng")
            self.live_pill.setStyleSheet(
                "QFrame#LiveBadge { background-color: #f3e8ff; "
                "border: 1.5px solid #d8b4fe; border-radius: 10px; }"
            )
            self.lbl_live.setStyleSheet(
                f"color: {COLORS['ai']}; font-size: 8.5pt; font-weight: 700; background: transparent;"
            )
            self.live_dot.set_active(True, COLORS["ai"])
            self._update_greenhouse_ui()
        else:
            if self._weather_data and self._weather_data.get("is_live"):
                self.lbl_live.setText("Đang trực tiếp")
                self.live_pill.setStyleSheet("")
                self.lbl_live.setStyleSheet(
                    f"color: {COLORS['live_text']}; font-size: 8.5pt; font-weight: 700; background: transparent;"
                )
                self.live_dot.set_active(True)
                self.card_temp.set_value(
                    f"{self._weather_data['current_temp']:.1f}",
                    self._weather_data["current_time_label"],
                )
                self.card_humi.set_value(
                    f"{self._weather_data['current_humi']:.1f}",
                    self._weather_data["current_time_label"],
                )
        self._update_ai_recommendations()

    def _open_sim_dialog(self):
        if self._sim_dialog is None:
            self._sim_dialog = SimulationControlDialog(self.sim, self)
            self._sim_dialog.conditions_changed.connect(self._on_sim_conditions_changed)
            self._sim_dialog.scenario_requested.connect(self._on_sim_scenario)
            self._sim_dialog.reset_requested.connect(self._on_sim_reset)
            self._sim_dialog.pause_toggled.connect(self._on_sim_pause)
            self._sim_dialog.speed_changed.connect(self._on_sim_speed)
            self._sim_dialog.auto_ai_toggled.connect(self._on_auto_ai_toggled)
        self._sim_dialog.sync_from_simulator()
        self._sim_dialog.show()
        self._sim_dialog.raise_()
        self._sim_dialog.activateWindow()

    def _ensure_sim_mode_on(self):
        if not self._sim_mode:
            self.btn_sim_mode.setChecked(True)

    def _on_sim_conditions_changed(self):
        self._ensure_sim_mode_on()
        self._soil_pct = int(round(self.sim.state.soil_pct))
        self._soil_threshold = int(round(self.sim.state.target_soil_min))
        self._light_lux = int(round(self.sim.state.ambient_light))
        self._update_greenhouse_ui()
        self._update_ai_recommendations()

    def _on_sim_scenario(self, key: str):
        self.sim.apply_scenario(key)
        self._ensure_sim_mode_on()
        if self._sim_dialog is not None:
            self._sim_dialog.sync_from_simulator()
        self._on_sim_conditions_changed()

    def _on_sim_reset(self):
        self.sim.reset()
        self._ensure_sim_mode_on()
        if self._sim_dialog is not None:
            self._sim_dialog.sync_from_simulator()
        self._on_sim_conditions_changed()

    def _on_sim_pause(self, paused: bool):
        self.sim.state.paused = paused

    def _on_sim_speed(self, speed: int):
        self.sim.state.speed = speed

    def _on_auto_ai_toggled(self, enabled: bool):
        self.sim.state.auto_apply_ai = enabled
        self.chk_auto_ai_main.blockSignals(True)
        self.chk_auto_ai_main.setChecked(enabled)
        self.chk_auto_ai_main.blockSignals(False)
        if self._sim_dialog is not None:
            self._sim_dialog.chk_auto_ai.blockSignals(True)
            self._sim_dialog.chk_auto_ai.setChecked(enabled)
            self._sim_dialog.chk_auto_ai.blockSignals(False)
        if enabled:
            self._apply_ai_recommendations()

    def _tick_greenhouse_sensors(self):
        devices = self._get_devices_state()
        if not self._sim_mode and self._weather_data and self._weather_data.get("is_live"):
            # Đồng bộ nền nhiệt/ẩm thực tế từ Open-Meteo để mô phỏng đất/ánh sáng sát thực
            self.sim.state.ambient_temp = self._weather_data["current_temp"]
            self.sim.state.ambient_humi = self._weather_data["current_humi"]
            self.sim.state.indoor_temp = self._weather_data["current_temp"]
            self.sim.state.indoor_humi = self._weather_data["current_humi"]

        self.sim.step(devices)
        self._soil_pct = int(round(self.sim.state.soil_pct))
        self._light_lux = int(round(self.sim.state.ambient_light))
        self._update_greenhouse_ui()
        self._update_ai_recommendations()

        if self._sim_dialog is not None and self._sim_dialog.isVisible():
            self._sim_dialog.sl_soil.set_value_silent(self.sim.state.soil_pct)

    def _open_soil_settings(self):
        dlg = SoilThresholdDialog(
            int(round(self.sim.state.soil_pct)),
            int(round(self.sim.state.target_soil_min)),
            self,
        )
        if dlg.exec_() == dlg.Accepted:
            soil_v, th_v = dlg.get_values()
            self.sim.set_conditions(soil_pct=soil_v)
            self.sim.set_thresholds(target_soil_min=th_v)
            self._soil_pct = soil_v
            self._soil_threshold = th_v
            if self._sim_dialog is not None:
                self._sim_dialog.sync_from_simulator()
            self._update_greenhouse_ui()
            self._update_ai_recommendations()

    def _update_greenhouse_ui(self):
        st = self.sim.state
        grow_on = self.card_grow_light.switch.isChecked()

        # Trong chế độ mô phỏng, nhiệt độ & độ ẩm KK phản hồi trực tiếp từ bộ mô phỏng
        if self._sim_mode:
            status = "Tạm dừng" if st.paused else f"Mô phỏng ({st.speed}x)"
            self.card_temp.set_value(
                f"{st.indoor_temp:.1f}",
                f"{status} • Ngoài: {st.ambient_temp:.1f}°C",
            )
            self.card_humi.set_value(
                f"{st.indoor_humi:.1f}",
                f"{status} • Ngoài: {st.ambient_humi:.0f}%",
            )

        is_dry = st.soil_pct < st.target_soil_min
        soil_meta = (
            f"Đất khô! Dưới ngưỡng {st.target_soil_min:.0f}%"
            if is_dry
            else f"Mô phỏng (ngưỡng {st.target_soil_min:.0f}%)"
        )
        self.card_soil.set_value(f"{st.soil_pct:.0f}", soil_meta)
        self.card_soil.set_alert(is_dry)

        display_lux = self.sim.get_effective_light(grow_on)
        light_meta = (
            f"Đèn quang hợp bật (+{int(self.sim.GROW_LIGHT_LUX)})"
            if grow_on
            else "Ánh sáng tự nhiên mô phỏng"
        )
        self.card_light.set_value(f"{display_lux:.0f}", light_meta)

    def _update_ai_recommendations(self):
        st = self.sim.state
        devices = self._get_devices_state()

        if self._sim_mode:
            cur_t, cur_h = st.indoor_temp, st.indoor_humi
        elif self._weather_data:
            cur_t = self._weather_data["current_temp"]
            cur_h = self._weather_data["current_humi"]
        else:
            cur_t, cur_h = st.indoor_temp, st.indoor_humi

        fc_t = self._ai_result["forecast_temps"] if (self._ai_result and not self._sim_mode) else None
        fc_h = self._ai_result["forecast_humis"] if (self._ai_result and not self._sim_mode) else None

        thresholds = {
            "target_temp_max": st.target_temp_max,
            "target_humi_min": st.target_humi_min,
            "target_soil_min": st.target_soil_min,
            "target_light_min": st.target_light_min,
        }
        recs = recommend_devices(
            temp=cur_t,
            humi=cur_h,
            soil=st.soil_pct,
            ambient_light=st.ambient_light,
            current_devices=devices,
            thresholds=thresholds,
            forecast_temps=fc_t,
            forecast_humis=fc_h,
        )
        self._last_ai_recs = recs

        card_map = {
            "pump": self.card_pump,
            "mist": self.card_mist,
            "fan": self.card_fan,
            "grow_light": self.card_grow_light,
        }
        for dev_id, card in card_map.items():
            rec = recs[dev_id]
            card.set_ai_suggestion(rec["action"], rec["reason"], rec["confidence"])

            short_name, chip = self._ai_chips[dev_id]
            if rec["action"]:
                chip.setText(f"{short_name}: BẬT")
                chip.setStyleSheet(
                    "background: #e6f9ef; border: 1.5px solid #86efac; border-radius: 9px; "
                    "padding: 3px 10px; font-size: 9pt; font-weight: 800; color: #15803d;"
                )
            else:
                chip.setText(f"{short_name}: TẮT")
                chip.setStyleSheet(
                    "background: #ffffff; border: 1.2px solid #d6e4f2; border-radius: 9px; "
                    "padding: 3px 10px; font-size: 9pt; font-weight: 700; color: #546e8a;"
                )
            chip.setToolTip(f"{rec['reason']} (Độ tin cậy {rec['confidence']}%)")

        if self.sim.state.auto_apply_ai and not self._applying_ai:
            self._apply_ai_recommendations()

    def _apply_ai_recommendations(self):
        if not self._last_ai_recs:
            return
        self._applying_ai = True
        try:
            card_map = {
                "pump": self.card_pump,
                "mist": self.card_mist,
                "fan": self.card_fan,
                "grow_light": self.card_grow_light,
            }
            for dev_id, card in card_map.items():
                target = bool(self._last_ai_recs[dev_id]["action"])
                if card.switch.isChecked() != target:
                    card.switch.setChecked(target)
        finally:
            self._applying_ai = False
        self._update_greenhouse_ui()
        self._update_ai_recommendations()

    # ---------- HIỆU ỨNG XOAY NÚT LÀM MỚI ----------
    def _spin_refresh_icon(self):
        self._refresh_angle = (self._refresh_angle + 18) % 360
        size = 18
        canvas = QPixmap(size, size)
        canvas.fill(Qt.transparent)
        p = QPainter(canvas)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.translate(size / 2, size / 2)
        p.rotate(self._refresh_angle)
        p.drawPixmap(
            int(-self._refresh_pix_base.width() / 2),
            int(-self._refresh_pix_base.height() / 2),
            self._refresh_pix_base,
        )
        p.end()
        self.btn_refresh.setIcon(QIcon(canvas))

    def _stop_refresh_spin(self):
        self._refresh_spin_timer.stop()
        self._refresh_angle = 0
        self.btn_refresh.setIcon(qta.icon("fa5s.sync-alt", color="#15803d"))

    # ---------- KẾT NỐI API OPEN-METEO ----------
    def _fetch_weather_async(self):
        if self._weather_worker is not None and self._weather_worker.isRunning():
            return

        selected = self.date_edit.date().toPyDate()
        self.btn_refresh.setEnabled(False)
        self.btn_refresh.setText(" Đang tải...")
        if hasattr(self, "_refresh_pix_base"):
            self._refresh_spin_timer.start(35)
        self.lbl_sync.setText("Open-Meteo  •  Đang đồng bộ dữ liệu...")

        self._weather_worker = WeatherWorker(selected, self)
        self._weather_worker.data_ready.connect(self._on_weather_ready)
        self._weather_worker.error_occurred.connect(self._on_weather_error)
        self._weather_worker.start()

    def _on_weather_ready(self, data: dict):
        self._weather_data = data
        self._stop_refresh_spin()
        self.btn_refresh.setEnabled(True)
        self.btn_refresh.setText(" Làm mới")

        # Cập nhật 2 thẻ cảm biến (chỉ ghi đè khi KHÔNG ở chế độ mô phỏng)
        if not self._sim_mode:
            self.card_temp.set_value(
                f"{data['current_temp']:.1f}", data["current_time_label"]
            )
            self.card_humi.set_value(
                f"{data['current_humi']:.1f}", data["current_time_label"]
            )

        # Cập nhật badge trạng thái & chấm radar
        if self._sim_mode:
            if data["is_live"]:
                self._train_ai_async(data)
        elif data["is_live"]:
            self.lbl_live.setText("Đang trực tiếp")
            self.live_pill.setStyleSheet("")
            self.lbl_live.setStyleSheet(
                f"color: {COLORS['live_text']}; font-size: 8.5pt; font-weight: 700; background: transparent;"
            )
            self.live_dot.set_active(True)
            self._train_ai_async(data)
        else:
            self._ai_result = None
            self.lbl_live.setText(f"Ngày {data['selected_date_str']}")
            self.live_pill.setStyleSheet(
                f"QFrame#LiveBadge {{ background-color: {COLORS['primary_soft']}; "
                f"border: 1.5px solid #bfdbfe; border-radius: 10px; }}"
            )
            self.lbl_live.setStyleSheet(
                f"color: {COLORS['primary']}; font-size: 8.5pt; font-weight: 700; background: transparent;"
            )
            self.live_dot.set_active(False)
            self._set_ai_badge("Ngày lịch sử", busy=True)
            self.lbl_ai_meta.setText(
                "Dự báo AI chỉ áp dụng cho ngày hiện tại (chế độ trực tiếp)"
            )
            for card in self.forecast_cards:
                card.clear_forecast()

        # Cập nhật thanh trạng thái dưới cùng
        self.lbl_sync.setText(
            f"Open-Meteo  •  Đồng bộ {data['sync_time']}  •  "
            "Tự cập nhật 10 phút/lần  •  Giờ Việt Nam (UTC+7)"
        )

        self._render_charts()
        self._update_ai_recommendations()

    def _on_weather_error(self, message: str):
        self._stop_refresh_spin()
        self.btn_refresh.setEnabled(True)
        self.btn_refresh.setText(" Làm mới")
        self.lbl_sync.setText(f"Open-Meteo  •  Lỗi: {message}")
        print(f"[WeatherAPI] {message}")

    # ---------- HUẤN LUYỆN & DỰ BÁO AI RANDOM FOREST ----------
    def _set_ai_badge(self, text: str, busy: bool = False):
        self.lbl_ai_status.setText(text)
        self.lbl_ai_status.setObjectName("AiBusyBadge" if busy else "AiReadyBadge")
        self.lbl_ai_status.style().unpolish(self.lbl_ai_status)
        self.lbl_ai_status.style().polish(self.lbl_ai_status)

    def _train_ai_async(self, data: dict):
        if self._ai_worker is not None and self._ai_worker.isRunning():
            return

        self._set_ai_badge("Đang huấn luyện...", busy=True)
        self.lbl_ai_meta.setText(
            "Đang huấn luyện Random Forest trên dữ liệu Open-Meteo..."
        )

        self._ai_worker = AIWorker(
            data["times"], data["temps"], data["humis"], horizon=6, parent=self
        )
        self._ai_worker.forecast_ready.connect(self._on_ai_ready)
        self._ai_worker.error_occurred.connect(self._on_ai_error)
        self._ai_worker.start()

    def _on_ai_ready(self, result: dict):
        self._ai_result = result
        self._set_ai_badge("Sẵn sàng", busy=False)
        self.lbl_ai_meta.setText(
            f"Mốc dự báo {result['anchor_label']}   •   "
            f"MAE nhiệt độ {result['mae_temp']:.2f} °C   •   "
            f"MAE độ ẩm {result['mae_humi']:.2f} điểm %"
        )

        for idx, (card, t_iso, tp, hm) in enumerate(zip(
            self.forecast_cards,
            result["forecast_times"],
            result["forecast_temps"],
            result["forecast_humis"],
        )):
            dt = datetime.strptime(t_iso, "%Y-%m-%dT%H:%M")
            card.set_forecast(
                dt.strftime("%H:%M"), dt.strftime("%d/%m"), tp, hm
            )
            # Hiệu ứng highlight lướt sóng lần lượt +1h → +6h
            QTimer.singleShot(idx * 90, card.pulse_highlight)

        self._render_charts()
        self._update_ai_recommendations()

    def _on_ai_error(self, message: str):
        self._ai_result = None
        self._set_ai_badge("Lỗi mô hình", busy=True)
        self.lbl_ai_meta.setText(f"Không chạy được AI: {message}")
        for card in self.forecast_cards:
            card.clear_forecast()
        print(f"[AI] {message}")

    def _render_charts(self):
        if not self._weather_data:
            return

        data = self._weather_data
        times = data["times"]
        temps = data["temps"]
        humis = data["humis"]

        # Ưu tiên kết quả dự báo Random Forest thật; nếu chưa xong thì chưa nối nét đứt
        if self._ai_result and data["is_live"]:
            fc_times = self._ai_result["forecast_times"]
            fc_temps = self._ai_result["forecast_temps"]
            fc_humis = self._ai_result["forecast_humis"]
        else:
            fc_times = []
            fc_temps = []
            fc_humis = []

        rng = self._current_range
        is_live = data["is_live"]

        if not is_live:
            s_times, s_temps, s_humis = times, temps, humis
            labels = [t[11:16] for t in s_times]
            show_ai = False
        elif rng == "Trong ngày":
            prefix = data["selected_date_iso"]
            idxs = [i for i, t in enumerate(times) if t.startswith(prefix)]
            if not idxs:
                idxs = list(range(max(0, len(times) - 24), len(times)))
            s_times = [times[i] for i in idxs]
            s_temps = [temps[i] for i in idxs]
            s_humis = [humis[i] for i in idxs]
            labels = [t[11:16] for t in s_times]
            show_ai = self.switch_ai.isChecked() and bool(fc_temps)
        elif rng == "7 ngày":
            n = 7 * 24
            s_times = times[-n:]
            s_temps = temps[-n:]
            s_humis = humis[-n:]
            labels = [f"{t[8:10]}/{t[5:7]} {t[11:13]}h" for t in s_times]
            show_ai = self.switch_ai.isChecked() and bool(fc_temps)
        else:
            n_map = {"6h": 6, "12h": 12, "24h": 24}
            n = n_map.get(rng, 24)
            s_times = times[-n:]
            s_temps = temps[-n:]
            s_humis = humis[-n:]
            labels = [t[11:16] for t in s_times]
            show_ai = self.switch_ai.isChecked() and bool(fc_temps)

        if show_ai:
            if rng == "7 ngày":
                fc_labels = [f"{t[8:10]}/{t[5:7]} {t[11:13]}h" for t in fc_times]
            else:
                fc_labels = [t[11:16] for t in fc_times]
            labels = labels + fc_labels
            self.chart_temp.update_data(labels, s_temps, fc_temps, True)
            self.chart_humi.update_data(labels, s_humis, fc_humis, True)
        else:
            self.chart_temp.update_data(labels, s_temps, None, False)
            self.chart_humi.update_data(labels, s_humis, None, False)

    def closeEvent(self, event):
        for worker in (self._weather_worker, self._ai_worker):
            if worker is not None and worker.isRunning():
                worker.wait(1500)
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(APP_QSS)
    win = SmartHomeWindow()
    win.show()
    sys.exit(app.exec_())
