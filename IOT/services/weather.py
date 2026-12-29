from datetime import datetime, date, timedelta, timezone
import requests
from PyQt5.QtCore import QThread, pyqtSignal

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
