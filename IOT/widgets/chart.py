import numpy as np
import matplotlib.colors as mcolors
from matplotlib.figure import Figure
from matplotlib.patches import Polygon
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QLabel

from theme import COLORS, apply_shadow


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
