import math
from datetime import datetime, timedelta
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from PyQt5.QtCore import QThread, pyqtSignal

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
