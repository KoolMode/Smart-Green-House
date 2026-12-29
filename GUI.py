import math
import random
import sys
from dataclasses import dataclass, asdict
from datetime import datetime, date, timedelta, timezone
from pathlib import Path

import numpy as np
import requests
import qtawesome as qta
import matplotlib.colors as mcolors
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.patches import Polygon
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

from PyQt5.QtCore import (
    Qt,
    QSize,
    QTimer,
    QDate,
    QDateTime,
    QRectF,
    QThread,
    QPropertyAnimation,
    QEasingCurve,
    pyqtProperty,
    pyqtSignal,
)
from PyQt5.QtGui import (
    QBrush,
    QColor,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PyQt5.QtWidgets import (
    QAbstractButton,
    QApplication,
    QButtonGroup,
    QCheckBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


# ====================================================================
# 1. ĐƯỜNG DẪN, BẢNG MÀU & STYLESHEET (THEME)
# ====================================================================

# ===== ĐƯỜNG DẪN DÙNG CHUNG =====
BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
LOGO_PATH = ASSETS_DIR / "hcmute.jpg"
BACKGROUND = ASSETS_DIR / "maxresdefault.jpg"

# ===== BẢNG MÀU: XANH TRẮNG HIỆN ĐẠI =====
COLORS = {
    "bg_top": "#e4effc",
    "bg_bottom": "#f0f6ff",
    "card_bg": "#ffffff",
    "text_primary": "#0f2544",
    "text_secondary": "#546e8a",
    "border": "#d6e4f2",
    "primary": "#1d6ec9",
    "primary_hover": "#155cb0",
    "primary_soft": "#e6f1ff",
    "primary_text": "#ffffff",
    "accent": "#0ea5e9",
    "accent_hover": "#0284c7",
    "accent_soft": "#e0f2fe",
    "accent_border": "#93c5fd",
    "accent_text": "#155cb0",
    "live_bg": "#e6f9ef",
    "live_text": "#15803d",
    "temp": "#ea6a1f",
    "temp_soft": "#fff1e6",
    "humidity": "#0284c7",
    "humidity_soft": "#e0f2fe",
    "soil": "#16a34a",
    "soil_soft": "#e6f8ed",
    "light": "#d97706",
    "light_soft": "#fef3c7",
    "mist": "#0ea5e9",
    "mist_soft": "#e0f2fe",
    "gas": "#0d9488",
    "gas_soft": "#e0f7f4",
    "ai": "#6d28d9",
    "ai_soft": "#f1ebff",
}


def apply_shadow(widget, blur=26, alpha=24, y_offset=5):
    """Tạo bóng đổ mềm mại, sâu hơn cho card."""
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setOffset(0, y_offset)
    shadow.setColor(QColor(15, 52, 110, alpha))
    widget.setGraphicsEffect(shadow)


# ===== STYLESHEET (QSS) =====
APP_QSS = f"""
QWidget#RootWidget {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 #dce9fa,
        stop:0.5 #eef5ff,
        stop:1 #dcebfa
    );
    font-family: "Segoe UI";
    color: {COLORS['text_primary']};
}}

QFrame#HeaderCard {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #ffffff,
        stop:0.75 #f8fbff,
        stop:1 #eff6ff
    );
    border: 1.5px solid #d5e4f5;
    border-top: 4px solid qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #1d6ec9, stop:0.5 #2563eb, stop:1 #0ea5e9
    );
    border-radius: 18px;
}}

QFrame#PlaceholderCard {{
    background-color: {COLORS['card_bg']};
    border: 1.5px solid {COLORS['border']};
    border-radius: 18px;
}}

QFrame#VDivider {{
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #38bdf8, stop:1 #1d6ec9
    );
    max-width: 3px;
    min-width: 3px;
    border-radius: 2px;
}}

QLabel#TitleLabel {{
    font-size: 17.5pt;
    font-weight: 800;
    color: #0f3f82;
    background: transparent;
}}

QLabel#ClockLabel {{
    font-size: 17pt;
    font-weight: 800;
    color: {COLORS['text_primary']};
    background: transparent;
}}

QLabel#SubText {{
    font-size: 9.8pt;
    color: {COLORS['text_secondary']};
    background: transparent;
}}

QLabel#LocationLabel {{
    font-size: 10.5pt;
    font-weight: 700;
    color: {COLORS['text_primary']};
    background: transparent;
}}

QFrame#LiveBadge {{
    background-color: {COLORS['live_bg']};
    border: 1.5px solid #86efac;
    border-radius: 11px;
}}

QDateEdit#DatePicker {{
    background-color: #f4f9ff;
    border: 1.5px solid #cfe0f2;
    border-radius: 11px;
    padding: 7px 13px;
    font-size: 10.3pt;
    font-weight: 700;
    color: {COLORS['text_primary']};
    min-width: 128px;
}}

QDateEdit#DatePicker::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: right center;
    width: 24px;
    border: none;
}}

QPushButton#NowButton {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #1d6ec9, stop:1 #0284c7
    );
    color: {COLORS['primary_text']};
    border: none;
    border-bottom: 3px solid #134e96;
    border-radius: 11px;
    padding: 8px 18px;
    font-size: 10.3pt;
    font-weight: 800;
}}

QPushButton#NowButton:hover {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #155cb0, stop:1 #0369a1
    );
}}

QPushButton#NowButton:pressed {{
    background-color: #134e96;
}}

QLabel#SectionTitle {{
    font-size: 10.5pt;
    font-weight: 800;
    color: {COLORS['accent_text']};
    background: transparent;
}}

/* ===== THẺ KÍNH MỜ (BƯỚC 3) ===== */
QFrame#GlassCard {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 rgba(255, 255, 255, 224),
        stop:1 rgba(244, 249, 255, 206)
    );
    border: 1.5px solid rgba(255, 255, 255, 245);
    border-radius: 17px;
}}

QFrame#GlassCard:hover {{
    background-color: rgba(255, 255, 255, 240);
    border: 2px solid #3b82f6;
}}

QLabel#DeviceName {{
    font-size: 12.6pt;
    font-weight: 800;
    color: {COLORS['text_primary']};
    background: transparent;
}}

QLabel#DeviceState {{
    font-size: 9.8pt;
    font-weight: 600;
    color: {COLORS['text_secondary']};
    background: transparent;
}}

QLabel#SensorTitle {{
    font-size: 10.5pt;
    font-weight: 700;
    color: {COLORS['text_secondary']};
    background: transparent;
}}

QLabel#SensorValue {{
    font-size: 21pt;
    font-weight: 800;
    color: {COLORS['text_primary']};
    background: transparent;
}}

QLabel#SensorUnit {{
    font-size: 12pt;
    font-weight: 700;
    color: {COLORS['text_secondary']};
    background: transparent;
}}

QLabel#SensorMeta {{
    font-size: 9.2pt;
    color: {COLORS['text_secondary']};
    background: transparent;
}}

QPushButton#IconBtn {{
    background-color: transparent;
    border: none;
    border-radius: 9px;
    padding: 5px;
}}

QPushButton#IconBtn:hover {{
    background-color: {COLORS['primary_soft']};
}}

QLabel#FooterText {{
    font-size: 9.2pt;
    font-weight: 600;
    color: {COLORS['text_secondary']};
    background: transparent;
}}

/* ===== TOOLBAR & BIỂU ĐỒ (BƯỚC 4) ===== */
QPushButton#RefreshBtn {{
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #ecfdf5, stop:1 #d1fae5
    );
    color: #15803d;
    border: 1.5px solid #86efac;
    border-radius: 11px;
    padding: 6px 14px;
    font-size: 9.6pt;
    font-weight: 700;
}}

QPushButton#RefreshBtn:hover {{
    background-color: #d1f2e0;
}}

QFrame#SegmentBar {{
    background-color: #ffffff;
    border: 1px solid {COLORS['border']};
    border-radius: 10px;
}}

QPushButton#SegmentBtn {{
    background-color: transparent;
    color: {COLORS['text_secondary']};
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 6px 11px;
    font-size: 9.3pt;
    font-weight: 600;
}}

QPushButton#SegmentBtn:hover {{
    color: {COLORS['primary']};
    background-color: #f0f6ff;
}}

QPushButton#SegmentBtn:checked {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #dbeafe, stop:1 #e0f2fe
    );
    color: #124ea3;
    border: 1px solid #93c5fd;
    font-weight: 800;
}}

QFrame#ChartCard {{
    background-color: #ffffff;
    border: 1.5px solid #dce8f5;
    border-radius: 17px;
}}

QLabel#ChartTitle {{
    font-size: 11.5pt;
    font-weight: 800;
    color: {COLORS['text_primary']};
    background: transparent;
}}

QLabel#ChartStats {{
    font-size: 9.3pt;
    font-weight: 600;
    color: {COLORS['text_secondary']};
    background: transparent;
}}

/* ===== KHU VỰC DỰ BÁO AI 6 GIỜ (BƯỚC 5) ===== */
QLabel#AiReadyBadge {{
    background-color: #e6f9ef;
    color: #15803d;
    border: 1.5px solid #86efac;
    border-radius: 10px;
    padding: 2px 11px;
    font-size: 9.2pt;
    font-weight: 800;
}}

QLabel#AiBusyBadge {{
    background-color: {COLORS['ai_soft']};
    color: {COLORS['ai']};
    border: 1.5px solid #c4b5fd;
    border-radius: 10px;
    padding: 2px 11px;
    font-size: 9.2pt;
    font-weight: 800;
}}

QLabel#AiMetaText {{
    font-size: 9.5pt;
    color: {COLORS['text_secondary']};
    background: transparent;
}}

QFrame#ForecastCard {{
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #ffffff, stop:1 #f8fbff
    );
    border: 1.5px solid #dce8f5;
    border-radius: 15px;
}}

QFrame#ForecastCard:hover {{
    border: 1.5px solid #8b5cf6;
    background-color: #faf7ff;
}}

QLabel#ForecastTime {{
    font-size: 12pt;
    font-weight: 800;
    color: {COLORS['text_primary']};
    background: transparent;
}}

QLabel#ForecastDate {{
    font-size: 9.2pt;
    color: {COLORS['text_secondary']};
    background: transparent;
}}

QLabel#HourPill {{
    background-color: {COLORS['ai_soft']};
    color: {COLORS['ai']};
    border: 1px solid #ddd6fe;
    border-radius: 8px;
    padding: 2px 8px;
    font-size: 8.8pt;
    font-weight: 800;
}}

QLabel#ForecastVal {{
    font-size: 10.6pt;
    font-weight: 800;
    color: {COLORS['text_primary']};
    background: transparent;
}}

/* ===== CHẾ ĐỘ MÔ PHỎNG & GỢI Ý AI ===== */
QPushButton#SimToggleBtn {{
    background-color: #f1f5f9;
    color: {COLORS['text_secondary']};
    border: 1.5px solid {COLORS['border']};
    border-radius: 11px;
    padding: 6px 13px;
    font-size: 9.5pt;
    font-weight: 700;
}}

QPushButton#SimToggleBtn:hover {{
    background-color: {COLORS['primary_soft']};
    color: {COLORS['primary']};
    border-color: #93c5fd;
}}

QPushButton#SimToggleBtn:checked {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #1d6ec9, stop:1 #0ea5e9
    );
    color: #ffffff;
    border-color: #1d6ec9;
}}

QPushButton#SimConfigBtn {{
    background-color: #ffffff;
    color: {COLORS['primary']};
    border: 1.5px solid #93c5fd;
    border-radius: 11px;
    padding: 6px 13px;
    font-size: 9.5pt;
    font-weight: 700;
}}

QPushButton#SimConfigBtn:hover {{
    background-color: {COLORS['primary_soft']};
}}

QFrame#AiSuggestBar {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #f5f3ff, stop:1 #eef6ff
    );
    border: 1.5px solid #d8d0fc;
    border-radius: 13px;
}}

QPushButton#ApplyAiBtn {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #7c3aed, stop:1 #4f46e5
    );
    color: #ffffff;
    border: none;
    border-radius: 10px;
    padding: 6px 14px;
    font-size: 9.3pt;
    font-weight: 800;
}}

QPushButton#ApplyAiBtn:hover {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #6d28d9, stop:1 #4338ca
    );
}}

QPushButton#FooterSimBtn {{
    background: transparent;
    border: none;
    color: {COLORS['accent_text']};
    font-size: 9.2pt;
    font-weight: 700;
    padding: 0 2px;
}}

QPushButton#FooterSimBtn:hover {{
    color: {COLORS['primary']};
    text-decoration: underline;
}}
"""


# ====================================================================
# 2. DỊCH VỤ THỜI TIẾT OPEN-METEO (WEATHER API)
# ====================================================================

# Tọa độ TP. Hồ Chí Minh (HCM-UTE, TP. Thủ Đức)
LATITUDE = 10.8505
LONGITUDE = 106.7719
VN_TZ = timezone(timedelta(hours=7))

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


def fetch_weather(selected_date: date = None, timeout: int = 12) -> dict:
    """Gọi API Open-Meteo (miễn phí, không cần API key) cho TP.HCM."""
    now_vn = datetime.now(VN_TZ)
    today_vn = now_vn.date()

    if selected_date is None:
        selected_date = today_vn

    is_live = selected_date >= today_vn

    if is_live:
        url = FORECAST_URL
        params = {
            "latitude": LATITUDE,
            "longitude": LONGITUDE,
            "hourly": "temperature_2m,relative_humidity_2m",
            "current": "temperature_2m,relative_humidity_2m",
            "timezone": "Asia/Ho_Chi_Minh",
            "past_days": 30,
            "forecast_days": 2,
        }
    else:
        days_ago = (today_vn - selected_date).days
        url = ARCHIVE_URL if days_ago > 85 else FORECAST_URL
        date_str = selected_date.strftime("%Y-%m-%d")
        params = {
            "latitude": LATITUDE,
            "longitude": LONGITUDE,
            "hourly": "temperature_2m,relative_humidity_2m",
            "start_date": date_str,
            "end_date": date_str,
            "timezone": "Asia/Ho_Chi_Minh",
        }

    resp = requests.get(url, params=params, timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()

    hourly = payload.get("hourly", {})
    all_times = hourly.get("time", [])
    all_temps = hourly.get("temperature_2m", [])
    all_humis = hourly.get("relative_humidity_2m", [])

    # Lọc bỏ giá trị None nếu có
    clean_times, clean_temps, clean_humis = [], [], []
    for t, tp, hm in zip(all_times, all_temps, all_humis):
        if tp is not None and hm is not None:
            clean_times.append(t)
            clean_temps.append(float(tp))
            clean_humis.append(float(hm))

    if not clean_times:
        raise ValueError("API không trả về dữ liệu theo giờ hợp lệ.")

    if is_live:
        # Tìm mốc giờ gần nhất <= hiện tại (theo giờ VN)
        now_key = now_vn.strftime("%Y-%m-%dT%H:00")
        now_idx = 0
        for i, t in enumerate(clean_times):
            if t <= now_key:
                now_idx = i
            else:
                break

        obs_times = clean_times[: now_idx + 1]
        obs_temps = clean_temps[: now_idx + 1]
        obs_humis = clean_humis[: now_idx + 1]

        # Lấy tối đa 6 giờ tiếp theo (tạm dùng dự báo Open-Meteo trước khi gắn AI Random Forest)
        fc_times = clean_times[now_idx + 1 : now_idx + 7]
        fc_temps = clean_temps[now_idx + 1 : now_idx + 7]
        fc_humis = clean_humis[now_idx + 1 : now_idx + 7]

        current = payload.get("current", {})
        cur_temp = float(current.get("temperature_2m", obs_temps[-1]))
        cur_humi = float(current.get("relative_humidity_2m", obs_humis[-1]))
        obs_dt = datetime.strptime(obs_times[-1], "%Y-%m-%dT%H:%M")
        cur_label = obs_dt.strftime("%d/%m/%Y • %H:%M")
    else:
        obs_times = clean_times
        obs_temps = clean_temps
        obs_humis = clean_humis
        fc_times, fc_temps, fc_humis = [], [], []

        cur_temp = obs_temps[-1]
        cur_humi = obs_humis[-1]
        obs_dt = datetime.strptime(obs_times[-1], "%Y-%m-%dT%H:%M")
        cur_label = obs_dt.strftime("%d/%m/%Y • %H:%M")

    return {
        "is_live": is_live,
        "selected_date_iso": selected_date.strftime("%Y-%m-%d"),
        "selected_date_str": selected_date.strftime("%d/%m/%Y"),
        "sync_time": now_vn.strftime("%d/%m/%Y %H:%M:%S"),
        "current_time_label": cur_label,
        "current_temp": cur_temp,
        "current_humi": cur_humi,
        "times": obs_times,
        "temps": obs_temps,
        "humis": obs_humis,
        "forecast_times": fc_times,
        "forecast_temps": fc_temps,
        "forecast_humis": fc_humis,
    }


class WeatherWorker(QThread):
    """Luồng nền gọi API Open-Meteo để không làm đơ giao diện."""

    data_ready = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)

    def __init__(self, selected_date: date = None, parent=None):
        super().__init__(parent)
        self.selected_date = selected_date

    def run(self):
        try:
            result = fetch_weather(self.selected_date)
            self.data_ready.emit(result)
        except requests.RequestException as exc:
            self.error_occurred.emit(f"Không kết nối được Open-Meteo: {exc}")
        except Exception as exc:
            self.error_occurred.emit(f"Lỗi xử lý dữ liệu thời tiết: {exc}")


# ====================================================================
# 3. DỊCH VỤ AI RANDOM FOREST & GỢI Ý THIẾT BỊ
# ====================================================================

MAX_LAG = 24
LAGS = (1, 2, 3, 6, 24)


def _build_feature_row(dt: datetime, temps_buf: list, humis_buf: list, idx: int) -> list:
    """Tạo vector đặc trưng cho bước thời gian `idx` từ chu kỳ giờ & các độ trễ."""
    angle = 2.0 * math.pi * dt.hour / 24.0
    row = [math.sin(angle), math.cos(angle)]
    for lag in LAGS:
        row.append(temps_buf[idx - lag])
    for lag in LAGS:
        row.append(humis_buf[idx - lag])
    return row


def train_and_forecast(
    times: list,
    temps: list,
    humis: list,
    horizon: int = 6,
) -> dict:
    """Huấn luyện Random Forest trên chuỗi giờ quá khứ và dự báo `horizon` giờ tới."""
    n = min(len(times), len(temps), len(humis))
    if n < 48:
        raise ValueError(f"Cần tối thiểu 48 giờ dữ liệu để huấn luyện AI (hiện có {n}).")

    times = list(times[:n])
    temps = [float(v) for v in temps[:n]]
    humis = [float(v) for v in humis[:n]]
    dts = [datetime.strptime(t, "%Y-%m-%dT%H:%M") for t in times]

    X, y_temp, y_humi = [], [], []
    for i in range(MAX_LAG, n):
        X.append(_build_feature_row(dts[i], temps, humis, i))
        y_temp.append(temps[i])
        y_humi.append(humis[i])

    X = np.asarray(X, dtype=float)
    y_temp = np.asarray(y_temp, dtype=float)
    y_humi = np.asarray(y_humi, dtype=float)

    # Đánh giá MAE trên 20% dữ liệu gần nhất (theo đúng thứ tự thời gian)
    split = max(12, int(len(X) * 0.8))
    if len(X) - split < 6:
        split = len(X) - 6

    X_train, X_val = X[:split], X[split:]
    yt_train, yt_val = y_temp[:split], y_temp[split:]
    yh_train, yh_val = y_humi[:split], y_humi[split:]

    rf_t_eval = RandomForestRegressor(
        n_estimators=100, max_depth=12, random_state=42, n_jobs=1
    )
    rf_h_eval = RandomForestRegressor(
        n_estimators=100, max_depth=12, random_state=42, n_jobs=1
    )
    rf_t_eval.fit(X_train, yt_train)
    rf_h_eval.fit(X_train, yh_train)

    mae_temp = float(mean_absolute_error(yt_val, rf_t_eval.predict(X_val)))
    mae_humi = float(mean_absolute_error(yh_val, rf_h_eval.predict(X_val)))

    # Huấn luyện lại trên toàn bộ lịch sử để dự báo tương lai tốt nhất
    rf_temp = RandomForestRegressor(
        n_estimators=120, max_depth=12, random_state=42, n_jobs=1
    )
    rf_humi = RandomForestRegressor(
        n_estimators=120, max_depth=12, random_state=42, n_jobs=1
    )
    rf_temp.fit(X, y_temp)
    rf_humi.fit(X, y_humi)

    # Dự báo cuốn chiếu từng giờ (recursive multi-step)
    buf_t = list(temps)
    buf_h = list(humis)
    last_dt = dts[-1]

    fc_times, fc_temps, fc_humis = [], [], []
    for step in range(1, horizon + 1):
        next_dt = last_dt + timedelta(hours=step)
        cur_idx = len(buf_t)
        feat = np.asarray(
            [_build_feature_row(next_dt, buf_t, buf_h, cur_idx)], dtype=float
        )
        pred_t = round(float(rf_temp.predict(feat)[0]), 1)
        pred_h = round(max(0.0, min(100.0, float(rf_humi.predict(feat)[0]))), 1)

        buf_t.append(pred_t)
        buf_h.append(pred_h)

        fc_times.append(next_dt.strftime("%Y-%m-%dT%H:%M"))
        fc_temps.append(pred_t)
        fc_humis.append(pred_h)

    return {
        "model_name": "Random Forest",
        "anchor_label": last_dt.strftime("%d/%m/%Y • %H:%M"),
        "train_samples": int(len(X)),
        "mae_temp": mae_temp,
        "mae_humi": mae_humi,
        "forecast_times": fc_times,
        "forecast_temps": fc_temps,
        "forecast_humis": fc_humis,
    }


class AIWorker(QThread):
    """Luồng nền huấn luyện Random Forest và trả về dự báo 6 giờ tới."""

    forecast_ready = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)

    def __init__(self, times: list, temps: list, humis: list, horizon: int = 6, parent=None):
        super().__init__(parent)
        self._times = list(times)
        self._temps = list(temps)
        self._humis = list(humis)
        self._horizon = horizon

    def run(self):
        try:
            result = train_and_forecast(
                self._times, self._temps, self._humis, self._horizon
            )
            self.forecast_ready.emit(result)
        except Exception as exc:
            self.error_occurred.emit(str(exc))


def recommend_devices(
    temp: float,
    humi: float,
    soil: float,
    ambient_light: float,
    current_devices: dict = None,
    thresholds: dict = None,
    forecast_temps: list = None,
    forecast_humis: list = None,
) -> dict:
    """Gợi ý bật/tắt 4 thiết bị nhà kính kết hợp điều kiện hiện tại & dự báo AI 6h."""
    current_devices = current_devices or {}
    thresholds = thresholds or {}

    t_max = float(thresholds.get("target_temp_max", 30.0))
    h_min = float(thresholds.get("target_humi_min", 55.0))
    s_min = float(thresholds.get("target_soil_min", 40.0))
    l_min = float(thresholds.get("target_light_min", 350.0))

    fc_t_max = max(forecast_temps) if forecast_temps else temp
    fc_h_min = min(forecast_humis) if forecast_humis else humi

    pump_now = bool(current_devices.get("pump", False))
    mist_now = bool(current_devices.get("mist", False))
    fan_now = bool(current_devices.get("fan", False))

    # 1. BƠM TƯỚI CÂY (dựa vào độ ẩm đất + dự báo sắp nóng/khô)
    soil_margin = s_min + (18.0 if pump_now else 0.0)
    if soil < s_min:
        conf = min(99, int(84 + (s_min - soil) * 0.8))
        pump_rec = {
            "action": True,
            "reason": f"Đất khô {soil:.0f}% (dưới ngưỡng {s_min:.0f}%)",
            "confidence": conf,
        }
    elif soil < s_min + 7.0 and (fc_t_max > t_max + 1.5 and fc_h_min < h_min):
        pump_rec = {
            "action": True,
            "reason": f"Dự báo AI sắp nóng {fc_t_max:.1f}°C, nên tưới trước",
            "confidence": 82,
        }
    elif pump_now and soil < soil_margin:
        pump_rec = {
            "action": True,
            "reason": f"Đang tưới bù ẩm đến ~{s_min + 18:.0f}% (hiện {soil:.0f}%)",
            "confidence": 80,
        }
    else:
        pump_rec = {
            "action": False,
            "reason": f"Độ ẩm đất đạt chuẩn ({soil:.0f}%)",
            "confidence": min(98, int(80 + max(0.0, soil - s_min) * 0.6)),
        }

    # 2. PHUN SƯƠNG (làm mát & bù ẩm không khí, tránh quá ẩm > 85%)
    if humi >= 86.0:
        mist_rec = {
            "action": False,
            "reason": f"Ẩm quá cao ({humi:.0f}%), tắt tránh nấm bệnh",
            "confidence": 96,
        }
    elif temp > t_max + (0.0 if not mist_now else -1.5) or humi < h_min + (0.0 if not mist_now else 6.0):
        reasons = []
        if temp > t_max:
            reasons.append(f"nhiệt {temp:.1f}°C > {t_max:.0f}°C")
        if humi < h_min:
            reasons.append(f"ẩm {humi:.0f}% < {h_min:.0f}%")
        if not reasons:
            reasons.append("duy trì làm mát ổn định")
        delta = max(temp - t_max, (h_min - humi) * 0.2, 0.5)
        mist_rec = {
            "action": True,
            "reason": "Bật làm mát/bù ẩm: " + " & ".join(reasons),
            "confidence": min(98, int(82 + delta * 3.0)),
        }
    elif fc_t_max > t_max + 3.0 and humi < 75.0:
        mist_rec = {
            "action": True,
            "reason": f"AI dự báo nhiệt sắp lên {fc_t_max:.1f}°C",
            "confidence": 79,
        }
    else:
        mist_rec = {
            "action": False,
            "reason": f"Nhiệt/ẩm ổn định ({temp:.1f}°C, {humi:.0f}%)",
            "confidence": 90,
        }

    # 3. QUẠT THÔNG GIÓ (giải nhiệt hoặc hút ẩm dư > 82%)
    if humi > 82.0:
        fan_rec = {
            "action": True,
            "reason": f"Ẩm dư cao ({humi:.0f}%), cần thông gió chống nấm",
            "confidence": min(97, int(83 + (humi - 82.0) * 1.2)),
        }
    elif temp > t_max - (0.5 if not fan_now else 2.2):
        fan_rec = {
            "action": True,
            "reason": f"Cần lưu thông giải nhiệt ({temp:.1f}°C)",
            "confidence": min(97, int(82 + max(0.0, temp - t_max) * 3.2)),
        }
    elif fc_t_max > t_max + 2.5:
        fan_rec = {
            "action": True,
            "reason": f"AI dự báo nóng tới {fc_t_max:.1f}°C trong 6h tới",
            "confidence": 78,
        }
    else:
        fan_rec = {
            "action": False,
            "reason": f"Không khí thoáng mát ({temp:.1f}°C, {humi:.0f}%)",
            "confidence": 91,
        }

    # 4. ĐÈN QUANG HỢP (dựa theo ánh sáng tự nhiên, tránh lãng phí điện)
    if ambient_light < l_min:
        grow_rec = {
            "action": True,
            "reason": f"Thiếu sáng tự nhiên ({ambient_light:.0f} < {l_min:.0f} lux)",
            "confidence": min(98, int(83 + (l_min - ambient_light) * 0.04)),
        }
    elif ambient_light >= l_min + 120.0:
        grow_rec = {
            "action": False,
            "reason": f"Đủ ánh sáng tự nhiên ({ambient_light:.0f} lux)",
            "confidence": 95,
        }
    else:
        grow_rec = {
            "action": False,
            "reason": f"Ánh sáng tạm đủ ({ambient_light:.0f} lux), tiết kiệm điện",
            "confidence": 76,
        }

    return {
        "pump": pump_rec,
        "mist": mist_rec,
        "fan": fan_rec,
        "grow_light": grow_rec,
    }


# ====================================================================
# 4. BỘ MÔ PHỎNG VẬT LÝ NHÀ KÍNH VÒNG KÍN
# ====================================================================

SCENARIOS = {
    "normal": {
        "label": "Bình thường",
        "ambient_temp": 30.0,
        "ambient_humi": 68.0,
        "soil_pct": 55.0,
        "ambient_light": 520.0,
    },
    "heatwave": {
        "label": "Nắng nóng",
        "ambient_temp": 38.0,
        "ambient_humi": 42.0,
        "soil_pct": 28.0,
        "ambient_light": 1150.0,
    },
    "rainy_night": {
        "label": "Mưa ẩm ban đêm",
        "ambient_temp": 23.5,
        "ambient_humi": 90.0,
        "soil_pct": 82.0,
        "ambient_light": 35.0,
    },
    "drought": {
        "label": "Hạn hán khô",
        "ambient_temp": 35.5,
        "ambient_humi": 34.0,
        "soil_pct": 18.0,
        "ambient_light": 900.0,
    },
}


@dataclass
class SimulationState:
    # Điều kiện môi trường bên ngoài (người dùng chỉnh trực tiếp)
    ambient_temp: float = 30.0
    ambient_humi: float = 68.0
    ambient_light: float = 520.0

    # Thông số thực tế bên trong nhà kính (bị ảnh hưởng bởi thiết bị đang bật)
    indoor_temp: float = 30.0
    indoor_humi: float = 68.0
    soil_pct: float = 55.0

    # Ngưỡng mục tiêu để AI gợi ý bật/tắt
    target_temp_max: float = 30.0
    target_humi_min: float = 55.0
    target_soil_min: float = 40.0
    target_light_min: float = 350.0

    # Cấu hình chạy mô phỏng
    speed: int = 1
    paused: bool = False
    auto_apply_ai: bool = False


class GreenhouseSimulator:
    """Bộ mô phỏng vật lý nhà kính vòng kín (điều kiện ↔ thiết bị)."""

    GROW_LIGHT_LUX = 480.0

    def __init__(self):
        self.state = SimulationState()

    def reset(self):
        self.state = SimulationState()

    def apply_scenario(self, key: str):
        sc = SCENARIOS.get(key)
        if not sc:
            return
        self.state.ambient_temp = sc["ambient_temp"]
        self.state.ambient_humi = sc["ambient_humi"]
        self.state.ambient_light = sc["ambient_light"]
        self.state.indoor_temp = sc["ambient_temp"]
        self.state.indoor_humi = sc["ambient_humi"]
        self.state.soil_pct = sc["soil_pct"]

    def set_conditions(
        self,
        ambient_temp: float = None,
        ambient_humi: float = None,
        soil_pct: float = None,
        ambient_light: float = None,
    ):
        """Cập nhật điều kiện môi trường từ GUI — đồng bộ ngay vào giá trị nhà kính."""
        if ambient_temp is not None:
            delta = float(ambient_temp) - self.state.ambient_temp
            self.state.ambient_temp = float(ambient_temp)
            self.state.indoor_temp = max(10.0, min(50.0, self.state.indoor_temp + delta))
        if ambient_humi is not None:
            delta = float(ambient_humi) - self.state.ambient_humi
            self.state.ambient_humi = float(ambient_humi)
            self.state.indoor_humi = max(10.0, min(99.0, self.state.indoor_humi + delta))
        if soil_pct is not None:
            self.state.soil_pct = max(0.0, min(100.0, float(soil_pct)))
        if ambient_light is not None:
            self.state.ambient_light = max(0.0, min(2000.0, float(ambient_light)))

    def set_thresholds(
        self,
        target_temp_max: float = None,
        target_humi_min: float = None,
        target_soil_min: float = None,
        target_light_min: float = None,
    ):
        if target_temp_max is not None:
            self.state.target_temp_max = float(target_temp_max)
        if target_humi_min is not None:
            self.state.target_humi_min = float(target_humi_min)
        if target_soil_min is not None:
            self.state.target_soil_min = float(target_soil_min)
        if target_light_min is not None:
            self.state.target_light_min = float(target_light_min)

    def get_effective_light(self, grow_light_on: bool) -> float:
        return self.state.ambient_light + (self.GROW_LIGHT_LUX if grow_light_on else 0.0)

    def step(self, devices: dict) -> dict:
        """Cập nhật 1 bước mô phỏng dựa trên trạng thái 4 thiết bị."""
        st = self.state
        if st.paused:
            return self.snapshot(bool(devices.get("grow_light", False)))

        dt = max(1, int(st.speed)) * 0.55

        pump_on = bool(devices.get("pump", False))
        mist_on = bool(devices.get("mist", False))
        fan_on = bool(devices.get("fan", False))
        grow_on = bool(devices.get("grow_light", False))

        # 1. Trôi tự nhiên về môi trường bên ngoài
        st.indoor_temp += (st.ambient_temp - st.indoor_temp) * 0.08 * dt
        st.indoor_humi += (st.ambient_humi - st.indoor_humi) * 0.08 * dt

        # Đất bốc hơi tự nhiên nhanh hơn khi trời nóng / hanh khô
        evap = 0.14 + max(0.0, st.indoor_temp - 24.0) * 0.03 + max(0.0, 65.0 - st.indoor_humi) * 0.008
        st.soil_pct -= evap * dt

        # 2. Tác động từ 4 thiết bị
        if pump_on:
            st.soil_pct += 2.6 * dt
            st.indoor_temp -= 0.06 * dt
            st.indoor_humi += 0.35 * dt

        if mist_on:
            st.indoor_temp -= 0.45 * dt
            st.indoor_humi += 2.1 * dt
            st.soil_pct += 0.25 * dt

        if fan_on:
            # Quạt giảm nhiệt nóng tích tụ & thoát ẩm dư chống nấm
            cool_target = min(st.ambient_temp, 27.5) if st.indoor_temp > 29.0 else st.ambient_temp
            st.indoor_temp += (cool_target - st.indoor_temp) * 0.16 * dt - 0.18 * dt
            if st.indoor_humi > 75.0:
                st.indoor_humi -= 1.2 * dt
            else:
                st.indoor_humi += (st.ambient_humi - st.indoor_humi) * 0.12 * dt

        if grow_on:
            st.indoor_temp += 0.07 * dt

        # 3. Nhiễu cảm biến thực tế nhỏ
        st.indoor_temp += random.uniform(-0.04, 0.04)
        st.indoor_humi += random.uniform(-0.12, 0.12)

        # 4. Giới hạn an toàn
        st.indoor_temp = round(max(10.0, min(50.0, st.indoor_temp)), 2)
        st.indoor_humi = round(max(10.0, min(99.0, st.indoor_humi)), 2)
        st.soil_pct = round(max(0.0, min(100.0, st.soil_pct)), 2)

        return self.snapshot(grow_on)

    def snapshot(self, grow_light_on: bool = False) -> dict:
        data = asdict(self.state)
        data["effective_light"] = round(self.get_effective_light(grow_light_on), 0)
        return data


# ====================================================================
# 5. WIDGET NÚT GẠT TOGGLE SWITCH
# ====================================================================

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


# ====================================================================
# 6. WIDGET THẺ THIẾT BỊ, THÔNG SỐ, DỰ BÁO & ICON HOẠT HÌNH
# ====================================================================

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


# ====================================================================
# 7. WIDGET BIỂU ĐỒ MATPLOTLIB
# ====================================================================

class WeatherChartCard(QFrame):
    """Card biểu đồ đường Matplotlib: vùng chuyển màu API + đường nét đứt AI."""

    def __init__(
        self,
        title: str,
        line_color: str,
        y_bounds: tuple = None,
        parent=None,
    ):
        super().__init__(parent)
        self._line_color = line_color
        self._ai_color = COLORS["ai"]
        self._y_bounds = y_bounds

        self.setObjectName("ChartCard")
        self.setAttribute(Qt.WA_StyledBackground, True)
        apply_shadow(self, blur=18, alpha=16, y_offset=3)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 8)
        root.setSpacing(4)

        # Header card: Tiêu đề + Min/TB/Max + Legend
        header = QHBoxLayout()
        header.setSpacing(10)

        lbl_title = QLabel(title)
        lbl_title.setObjectName("ChartTitle")
        header.addWidget(lbl_title)

        header.addStretch(1)

        self.lbl_stats = QLabel("Min --   TB --   Max --")
        self.lbl_stats.setObjectName("ChartStats")
        header.addWidget(self.lbl_stats)

        lbl_api = QLabel(
            f'<span style="color:{line_color}; font-weight:800;">—</span> API'
        )
        lbl_api.setObjectName("ChartStats")
        header.addWidget(lbl_api)

        self.lbl_ai = QLabel(
            f'<span style="color:{self._ai_color}; font-weight:800;">--</span> AI'
        )
        self.lbl_ai.setObjectName("ChartStats")
        header.addWidget(self.lbl_ai)

        root.addLayout(header)

        # Canvas Matplotlib
        self.figure = Figure(figsize=(6, 2.2), dpi=100, facecolor="#ffffff")
        self.ax = self.figure.add_subplot(111)
        self.canvas = FigureCanvasQTAgg(self.figure)
        root.addWidget(self.canvas, stretch=1)

    def update_data(
        self,
        labels: list,
        api_values: list,
        ai_values: list = None,
        show_ai: bool = True,
    ):
        ax = self.ax
        ax.clear()
        ax.set_facecolor("#ffffff")

        if not api_values:
            self.lbl_stats.setText("Min --   TB --   Max --")
            self.canvas.draw_idle()
            return

        y_api = np.array(api_values, dtype=float)
        x_api = np.arange(len(y_api))

        # Cập nhật Min / TB / Max
        self.lbl_stats.setText(
            f"Min {y_api.min():.1f}   TB {y_api.mean():.1f}   Max {y_api.max():.1f}"
        )

        # Xác định giới hạn trục Y
        all_y = y_api
        has_ai = bool(show_ai and ai_values and len(ai_values) > 0)
        self.lbl_ai.setVisible(bool(show_ai))

        if has_ai:
            y_ai_part = np.array(ai_values, dtype=float)
            all_y = np.concatenate([y_api, y_ai_part])

        if self._y_bounds is not None:
            y_min, y_max = self._y_bounds
        else:
            pad = max(1.0, (all_y.max() - all_y.min()) * 0.18)
            y_min = np.floor(all_y.min() - pad)
            y_max = np.ceil(all_y.max() + pad)

        # Vùng gradient mờ dưới đường API
        if len(x_api) >= 2:
            verts = [(x_api[0], y_min)] + list(zip(x_api, y_api)) + [(x_api[-1], y_min)]
            poly = Polygon(verts, facecolor="none", edgecolor="none")
            ax.add_patch(poly)

            rgb = mcolors.to_rgb(self._line_color)
            grad = np.zeros((256, 1, 4))
            grad[:, 0, :3] = rgb
            grad[:, 0, 3] = np.linspace(0.02, 0.28, 256)

            im = ax.imshow(
                grad,
                aspect="auto",
                origin="lower",
                extent=[x_api[0], x_api[-1], y_min, max(y_api.max(), y_min + 0.1)],
                zorder=1,
            )
            im.set_clip_path(poly)

        # Đường API chính
        ax.plot(
            x_api,
            y_api,
            color=self._line_color,
            linewidth=2.2,
            solid_capstyle="round",
            zorder=3,
        )

        # Đoạn dự báo AI (mốc dọc + nền tím nhạt + đường nét đứt chấm rỗng)
        total_len = len(y_api)
        if has_ai:
            now_idx = x_api[-1]
            x_ai = np.arange(now_idx, now_idx + len(ai_values) + 1)
            y_ai = np.concatenate([[y_api[-1]], np.array(ai_values, dtype=float)])
            total_len = int(x_ai[-1]) + 1

            ax.axvline(
                now_idx,
                color=self._ai_color,
                linestyle="--",
                linewidth=1.1,
                alpha=0.85,
                zorder=2,
            )
            ax.axvspan(
                now_idx,
                x_ai[-1],
                color=self._ai_color,
                alpha=0.06,
                zorder=0,
            )
            ax.plot(
                x_ai,
                y_ai,
                color=self._ai_color,
                linestyle="--",
                linewidth=1.8,
                marker="o",
                markersize=4.5,
                markerfacecolor="#ffffff",
                markeredgewidth=1.4,
                zorder=4,
            )

        # Căn giới hạn & làm sạch trục
        ax.set_xlim(0, max(1, total_len - 1))
        ax.set_ylim(y_min, y_max)

        # Chọn nhãn trục X thưa cho không bị đè chữ
        if labels:
            step = max(1, len(labels) // 7)
            ticks = list(range(0, len(labels), step))
            if (len(y_api) - 1) not in ticks and has_ai:
                ticks.append(len(y_api) - 1)
            ticks = sorted(set(t for t in ticks if t < len(labels)))
            ax.set_xticks(ticks)
            ax.set_xticklabels([labels[t] for t in ticks], fontsize=9, color="#546e8a")

        ax.tick_params(axis="y", labelsize=9, colors="#546e8a", length=0)
        ax.tick_params(axis="x", length=0, pad=5)
        ax.grid(axis="y", color="#edf2f7", linewidth=0.9, zorder=0)

        for spine in ("top", "right", "left"):
            ax.spines[spine].set_visible(False)
        ax.spines["bottom"].set_color("#e2e8f0")

        self.figure.subplots_adjust(left=0.065, right=0.985, top=0.94, bottom=0.17)
        self.canvas.draw_idle()


# ====================================================================
# 8. HỘP THOẠI ĐIỀU CHỈNH ĐIỀU KIỆN MÔ PHỎNG
# ====================================================================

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


# ====================================================================
# 9. CỬA SỔ CHÍNH (MAIN WINDOW)
# ====================================================================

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
