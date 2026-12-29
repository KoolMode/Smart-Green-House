from pathlib import Path
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QGraphicsDropShadowEffect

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
