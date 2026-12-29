from dataclasses import dataclass, asdict
import random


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
