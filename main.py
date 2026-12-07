"""
main.py
Ứng dụng Kích hoạt Windows qua điện thoại (Phone Activation Tool)
Tích hợp Hệ thống Tự động hóa Macro (Auto Click, Di chuột, Copy/Paste, Phím tắt).
"""

import sys
import os
import re
import pyautogui
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QFrame, QTabWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QSpinBox, QDoubleSpinBox,
    QFileDialog, QMessageBox, QAbstractItemView, QGroupBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QIcon, QPixmap, QPainter, QColor, QPen, QBrush

import activation_backend
import macro_engine
from macro_engine import ActionType, ACTION_NAMES, MacroAction


def resource_path(relative_path):
    """Lấy đường dẫn tài nguyên tĩnh, hoạt động cả khi chạy mã nguồn hoặc sau khi đóng gói .exe."""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def create_app_icon() -> QIcon:
    """Tạo hoặc nạp icon ứng dụng chiếc chìa khóa kích hoạt thanh lịch."""
    icon_file = resource_path("app_icon.ico")
    if os.path.exists(icon_file):
        return QIcon(icon_file)
    
    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    
    p.setBrush(QBrush(QColor("#1b7340")))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(4, 4, 56, 56, 14, 14)

    p.setPen(QPen(QColor("#ffffff"), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawEllipse(18, 18, 16, 16)
    p.drawLine(32, 32, 46, 46)
    p.drawLine(41, 41, 46, 36)
    p.drawLine(46, 46, 51, 41)
    p.end()
    return QIcon(pix)


class ActivationWorker(QThread):
    """Luồng phụ thực thi lệnh kích hoạt ngầm để giao diện không bị gián đoạn."""
    finished = pyqtSignal(bool, str)

    def __init__(self, cid_raw, iid_raw=""):
        super().__init__()
        self.cid_raw = cid_raw
        self.iid_raw = iid_raw

    def run(self):
        success, message = activation_backend.activate_with_confirmation_id(self.cid_raw, self.iid_raw)
        self.finished.emit(success, message)


class PhoneActivationApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.licensing_info = {}
        self.current_region_key = activation_backend.DEFAULT_REGION
        self.macro_actions: list[MacroAction] = []
        self.macro_runner = None
        self.coord_picker = None

        self.init_data()
        self.init_ui()
        
        # Mặc định vùng hệ thống là China (GeoID = 45)
        activation_backend.set_windows_geoid(45)

        # Nạp kịch bản mẫu ban đầu
        self.macro_actions = macro_engine.get_default_sample_macro()
        self.refresh_macro_table()

        # Khởi chạy bộ lắng nghe phím tắt toàn cục (F6, F7, ESC)
        self.init_global_hotkeys()

        # Tự động copy Installation ID vào clipboard khi mở app
        QTimer.singleShot(150, self.auto_copy_on_startup)

    def init_data(self):
        """Lấy thông tin bản quyền từ hệ thống."""
        self.licensing_info = activation_backend.get_windows_licensing_info()

    def init_ui(self):
        comp_name = self.licensing_info.get("computer_name", "WINDOWS-PC")
        self.setWindowTitle(f"Kích hoạt qua điện thoại & Tự động hóa Macro - {comp_name}")
        self.setFixedSize(860, 520)
        self.setWindowIcon(create_app_icon())

        central_widget = QWidget(self)
        central_widget.setObjectName("centralWidget")
        self.setCentralWidget(central_widget)

        # Áp dụng Stylesheet hiện đại
        self.setStyleSheet("""
            QWidget#centralWidget {
                background-color: #f7f7f7;
            }
            QLabel {
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLineEdit, QSpinBox, QDoubleSpinBox {
                font-family: 'Segoe UI', Arial, sans-serif;
                border: 1px solid #c9ced6;
                border-radius: 3px;
                padding: 4px 8px;
                background-color: #ffffff;
                color: #111111;
                font-size: 13px;
                selection-background-color: #0078d7;
                selection-color: #ffffff;
            }
            QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {
                border: 1.5px solid #0078d7;
            }
            QComboBox {
                font-family: 'Segoe UI', Arial, sans-serif;
                border: 1px solid #c9ced6;
                border-radius: 3px;
                padding: 3px 8px;
                background-color: #ffffff;
                color: #222222;
                font-size: 12px;
                min-height: 22px;
            }
            QComboBox:hover {
                border-color: #9ca3af;
            }
            QComboBox:focus {
                border: 1.5px solid #0078d7;
            }
            QComboBox QAbstractItemView {
                background-color: #ffffff;
                color: #222222;
                border: 1px solid #c9ced6;
                selection-background-color: #e0f2fe;
                selection-color: #0369a1;
                outline: 0px;
            }
            QComboBox QAbstractItemView::item {
                background-color: #ffffff;
                color: #222222;
                padding: 4px 8px;
                min-height: 22px;
            }
            QComboBox QAbstractItemView::item:selected,
            QComboBox QAbstractItemView::item:hover {
                background-color: #e0f2fe;
                color: #0369a1;
            }
            QTabWidget::pane {
                border: 1px solid #d1d5db;
                background-color: #ffffff;
                border-radius: 4px;
                top: -1px;
            }
            QTabBar::tab {
                font-family: 'Segoe UI', Arial, sans-serif;
                background: #eef1f4;
                border: 1px solid #d1d5db;
                padding: 7px 18px;
                font-size: 12.5px;
                font-weight: 500;
                color: #374151;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 3px;
            }
            QTabBar::tab:selected {
                background: #ffffff;
                border-bottom-color: #ffffff;
                color: #1b7340;
                font-weight: bold;
            }
            QPushButton {
                font-family: 'Segoe UI', Arial, sans-serif;
                background-color: #ffffff;
                border: 1px solid #cfd3d8;
                border-radius: 3px;
                padding: 5px 14px;
                font-size: 12px;
                color: #222222;
            }
            QPushButton:hover {
                background-color: #f0f2f5;
                border-color: #9ca3af;
            }
            QPushButton:pressed {
                background-color: #e5e7eb;
            }
            QPushButton#btnActivate {
                background-color: #f8fbf8;
                border: 1px solid #a8d5a8;
                border-radius: 4px;
                padding: 6px 26px;
                font-size: 13px;
                font-weight: 500;
                color: #1b7340;
                min-width: 90px;
                min-height: 20px;
            }
            QPushButton#btnActivate:hover {
                background-color: #eef8ee;
                border-color: #66bb6a;
            }
            QPushButton#btnActivate:pressed {
                background-color: #dceddc;
            }
            QPushButton#btnRunMacro {
                background-color: #1b7340;
                border: 1px solid #155d34;
                border-radius: 4px;
                padding: 7px 20px;
                font-size: 13px;
                font-weight: bold;
                color: #ffffff;
            }
            QPushButton#btnRunMacro:hover {
                background-color: #248a4f;
            }
            QPushButton#btnStopMacro {
                background-color: #dc2626;
                border: 1px solid #b91c1c;
                border-radius: 4px;
                padding: 7px 18px;
                font-size: 13px;
                font-weight: bold;
                color: #ffffff;
            }
            QPushButton#btnStopMacro:hover {
                background-color: #ef4444;
            }
            QTableWidget {
                background-color: #ffffff;
                color: #111111;
                border: 1px solid #e5e7eb;
                gridline-color: #f1f5f9;
                selection-background-color: #e0f2fe;
                selection-color: #0369a1;
                font-size: 12px;
            }
            QTableWidget::item {
                background-color: #ffffff;
                color: #1f2937;
                padding: 4px 6px;
            }
            QTableWidget::item:selected {
                background-color: #e0f2fe;
                color: #0369a1;
            }
            QHeaderView::section {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                padding: 4px 8px;
                font-weight: bold;
                font-size: 11.5px;
                color: #334155;
            }
            QTableCornerButton::section {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
            }
            QFrame#separatorLine {
                color: #dddddd;
                background-color: #dddddd;
                border: none;
                max-height: 1px;
                min-height: 1px;
            }
        """)

        root_layout = QVBoxLayout(central_widget)
        root_layout.setContentsMargins(14, 10, 14, 10)
        root_layout.setSpacing(6)

        # Tab Widget chính
        self.tabs = QTabWidget(self)
        root_layout.addWidget(self.tabs)

        # Tab 1: Kích hoạt Windows
        tab_activate = QWidget()
        self.setup_activation_tab(tab_activate)
        self.tabs.addTab(tab_activate, "⚡ Kích hoạt Windows")

        # Tab 2: Tự động hóa Macro
        tab_macro = QWidget()
        self.setup_macro_tab(tab_macro)
        self.tabs.addTab(tab_macro, "🤖 Tự động hóa (Macro)")

    # =========================================================================
    # TAB 1: KÍCH HOẠT WINDOWS
    # =========================================================================
    def setup_activation_tab(self, tab):
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(20, 14, 20, 14)
        layout.setSpacing(7)

        # 1. Header thông tin bản quyền
        self.lbl_header = QLabel(tab)
        self.lbl_header.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.lbl_header.setStyleSheet("color: #1b7340;")
        self.update_header_text()
        layout.addWidget(self.lbl_header)

        # 2. Thanh cấu hình Vùng kích hoạt (China mặc định)
        row_region = QHBoxLayout()
        row_region.setSpacing(8)

        lbl_region_tag = QLabel("Vùng kích hoạt:", tab)
        lbl_region_tag.setFont(QFont("Segoe UI", 9))
        lbl_region_tag.setStyleSheet("color: #374151; font-weight: 500;")
        row_region.addWidget(lbl_region_tag)

        self.cb_region = QComboBox(tab)
        self.cb_region.addItem("🇨🇳 Trung Quốc (China) - Khuyên dùng", "China")
        self.cb_region.addItem("🇻🇳 Việt Nam (Vietnam)", "Vietnam")
        self.cb_region.addItem("🇺🇸 Hoa Kỳ (United States)", "United States")
        self.cb_region.addItem("🇬🇧 Vương quốc Anh (United Kingdom)", "United Kingdom")
        self.cb_region.currentIndexChanged.connect(self.on_region_changed)
        row_region.addWidget(self.cb_region)

        self.lbl_region_hotline = QLabel("", tab)
        self.lbl_region_hotline.setFont(QFont("Segoe UI", 9))
        self.lbl_region_hotline.setStyleSheet("color: #4b5563; padding-left: 6px;")
        self.update_region_hotline_label()
        row_region.addWidget(self.lbl_region_hotline)

        row_region.addStretch()

        self.btn_slui4 = QPushButton("Mở slui 4", tab)
        self.btn_slui4.setToolTip("Mở giao diện Kích hoạt qua điện thoại gốc của Windows (slui 4)")
        self.btn_slui4.clicked.connect(self.on_slui4_clicked)
        row_region.addWidget(self.btn_slui4)

        # Nút chuyển sang tab macro nhanh
        btn_goto_macro = QPushButton("⚙️ Cấu hình Macro", tab)
        btn_goto_macro.setStyleSheet("color: #0369a1; font-weight: 500;")
        btn_goto_macro.clicked.connect(lambda: self.tabs.setCurrentIndex(1))
        row_region.addWidget(btn_goto_macro)

        layout.addLayout(row_region)

        layout.addSpacing(3)

        # 3. Bước 1
        lbl_step1 = QLabel("Bước 1. Installation ID - gửi cho đối tác (Zalo/email) để họ lấy Confirmation ID:", tab)
        lbl_step1.setFont(QFont("Segoe UI", 9))
        lbl_step1.setStyleSheet("color: #222222;")
        layout.addWidget(lbl_step1)

        self.txt_iid = QLineEdit(tab)
        self.txt_iid.setReadOnly(True)
        self.txt_iid.setFixedHeight(34)
        self.txt_iid.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.txt_iid.setText(self.licensing_info.get("iid_formatted", ""))
        layout.addWidget(self.txt_iid)

        # Hàng nút Bước 1
        row_btn_step1 = QHBoxLayout()
        row_btn_step1.setSpacing(8)

        self.btn_copy_group = QPushButton("Copy (theo nhóm)", tab)
        self.btn_copy_group.clicked.connect(self.on_copy_group_clicked)
        row_btn_step1.addWidget(self.btn_copy_group)

        self.btn_copy_raw = QPushButton("Copy (liền, chỉ số)", tab)
        self.btn_copy_raw.clicked.connect(self.on_copy_raw_clicked)
        row_btn_step1.addWidget(self.btn_copy_raw)

        self.btn_copy_with_region = QPushButton("Copy (+ Vùng)", tab)
        self.btn_copy_with_region.setToolTip("Sao chép cả Tên Vùng và dãy Installation ID gửi đối tác")
        self.btn_copy_with_region.clicked.connect(self.on_copy_with_region_clicked)
        row_btn_step1.addWidget(self.btn_copy_with_region)

        self.btn_reload = QPushButton("Lấy lại", tab)
        self.btn_reload.clicked.connect(self.on_reload_clicked)
        row_btn_step1.addWidget(self.btn_reload)

        self.lbl_copy_status = QLabel("", tab)
        self.lbl_copy_status.setFont(QFont("Segoe UI", 9))
        self.lbl_copy_status.setStyleSheet("color: #1b7340; padding-left: 6px;")
        row_btn_step1.addWidget(self.lbl_copy_status)

        row_btn_step1.addStretch()
        layout.addLayout(row_btn_step1)

        layout.addSpacing(6)

        # 4. Bước 2
        lbl_step2 = QLabel("Bước 2. Dán Confirmation ID đối tác gửi lại (dán cả dãy, có dấu cách hay gạch đều được):", tab)
        lbl_step2.setFont(QFont("Segoe UI", 9))
        lbl_step2.setStyleSheet("color: #222222;")
        layout.addWidget(lbl_step2)

        self.txt_cid = QLineEdit(tab)
        self.txt_cid.setFixedHeight(34)
        self.txt_cid.setFont(QFont("Segoe UI", 10))
        self.txt_cid.setPlaceholderText("300805-165752-153343-708964-711992-988406-404760-463994")
        self.txt_cid.textChanged.connect(self.on_cid_text_changed)
        self.txt_cid.returnPressed.connect(self.on_activate_clicked)
        layout.addWidget(self.txt_cid)

        # Kẻ ngang phân cách
        sep_line = QFrame(tab)
        sep_line.setObjectName("separatorLine")
        sep_line.setFrameShape(QFrame.Shape.HLine)
        sep_line.setFrameShadow(QFrame.Shadow.Plain)
        layout.addWidget(sep_line)

        # Hàng đếm ký tự & Nút Kích hoạt
        row_step2_sub = QHBoxLayout()
        row_step2_sub.setContentsMargins(0, 2, 0, 0)

        self.lbl_counter = QLabel("0 / 48 chữ số", tab)
        self.lbl_counter.setFont(QFont("Segoe UI", 9))
        self.lbl_counter.setStyleSheet("color: #6b7280;")
        row_step2_sub.addWidget(self.lbl_counter)

        row_step2_sub.addStretch()

        self.btn_activate = QPushButton("Kích hoạt", tab)
        self.btn_activate.setObjectName("btnActivate")
        self.btn_activate.clicked.connect(self.on_activate_clicked)
        row_step2_sub.addWidget(self.btn_activate)

        layout.addLayout(row_step2_sub)

        layout.addSpacing(4)

        # 5. Thông báo kết quả kích hoạt
        self.lbl_result = QLabel("", tab)
        self.lbl_result.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.lbl_result.setStyleSheet("color: #1b7340;")
        self.lbl_result.setWordWrap(True)
        layout.addWidget(self.lbl_result)

        layout.addStretch()

        # 6. Lưu ý chân trang
        lbl_note = QLabel(
            "Lưu ý: Confirmation ID chỉ khớp với Installation ID hiện tại. Không cài key khác trên máy cho tới khi nhập xong.",
            tab
        )
        lbl_note.setFont(QFont("Segoe UI", 9))
        lbl_note.setStyleSheet("color: #666666;")
        lbl_note.setWordWrap(True)
        layout.addWidget(lbl_note)

    # =========================================================================
    # TAB 2: TỰ ĐỘNG HÓA MACRO
    # =========================================================================
    def setup_macro_tab(self, tab):
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(6)

        # Thanh hướng dẫn phím tắt
        row_shortcuts = QHBoxLayout()
        lbl_sh = QLabel("⚡ Phím tắt nhanh:  [ F6 = Chạy kịch bản ]   [ F7 = Bắt tọa độ chuột ]   [ ESC = Dừng khẩn cấp ]", tab)
        lbl_sh.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_sh.setStyleSheet("color: #1e40af; background: #eff6ff; padding: 4px 10px; border-radius: 4px; border: 1px solid #bfdbfe;")
        row_shortcuts.addWidget(lbl_sh)
        row_shortcuts.addStretch()
        layout.addLayout(row_shortcuts)

        # Bảng danh sách hành động
        self.tbl_macro = QTableWidget(tab)
        self.tbl_macro.verticalHeader().setVisible(False)
        self.tbl_macro.setColumnCount(5)
        self.tbl_macro.setHorizontalHeaderLabels(["#", "Hành động", "Chi tiết thao tác", "Chờ (s)", "Ghi chú"])
        self.tbl_macro.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tbl_macro.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl_macro.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_macro.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_macro.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tbl_macro.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_macro.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_macro.setFixedHeight(160)
        layout.addWidget(self.tbl_macro)

        # Hàng nút điều chỉnh danh sách
        row_tbl_ctrl = QHBoxLayout()
        row_tbl_ctrl.setSpacing(6)

        btn_up = QPushButton("⬆️ Lên", tab)
        btn_up.clicked.connect(self.on_macro_move_up)
        row_tbl_ctrl.addWidget(btn_up)

        btn_down = QPushButton("⬇️ Xuống", tab)
        btn_down.clicked.connect(self.on_macro_move_down)
        row_tbl_ctrl.addWidget(btn_down)

        btn_del = QPushButton("🗑️ Xóa bước", tab)
        btn_del.clicked.connect(self.on_macro_delete_step)
        row_tbl_ctrl.addWidget(btn_del)

        btn_clear = QPushButton("🧹 Xóa hết", tab)
        btn_clear.clicked.connect(self.on_macro_clear_all)
        row_tbl_ctrl.addWidget(btn_clear)

        row_tbl_ctrl.addStretch()

        btn_sample = QPushButton("📋 Kịch bản mẫu", tab)
        btn_sample.clicked.connect(self.on_macro_load_sample)
        row_tbl_ctrl.addWidget(btn_sample)

        btn_save = QPushButton("💾 Lưu (.json)", tab)
        btn_save.clicked.connect(self.on_macro_save_file)
        row_tbl_ctrl.addWidget(btn_save)

        btn_load = QPushButton("📂 Mở file", tab)
        btn_load.clicked.connect(self.on_macro_load_file)
        row_tbl_ctrl.addWidget(btn_load)

        layout.addLayout(row_tbl_ctrl)

        # Khu vực Thêm thao tác mới (Add Action Group)
        grp_add = QGroupBox("Thêm thao tác mới vào kịch bản", tab)
        grp_add.setStyleSheet("QGroupBox { font-weight: bold; color: #1f2937; border: 1px solid #d1d5db; border-radius: 4px; margin-top: 6px; padding-top: 10px; }")
        grp_layout = QVBoxLayout(grp_add)
        grp_layout.setContentsMargins(10, 8, 10, 8)
        grp_layout.setSpacing(6)

        row_add1 = QHBoxLayout()
        row_add1.setSpacing(6)

        row_add1.addWidget(QLabel("Loại hành động:", tab))
        self.cb_action_type = QComboBox(tab)
        for act_id, act_name in ACTION_NAMES.items():
            self.cb_action_type.addItem(act_name, act_id)
        self.cb_action_type.currentIndexChanged.connect(self.on_action_type_changed)
        row_add1.addWidget(self.cb_action_type)

        # Ô tọa độ X, Y
        self.lbl_x = QLabel("X:", tab)
        row_add1.addWidget(self.lbl_x)
        self.sp_x = QSpinBox(tab)
        self.sp_x.setRange(0, 9999)
        self.sp_x.setValue(500)
        row_add1.addWidget(self.sp_x)

        self.lbl_y = QLabel("Y:", tab)
        row_add1.addWidget(self.lbl_y)
        self.sp_y = QSpinBox(tab)
        self.sp_y.setRange(0, 9999)
        self.sp_y.setValue(300)
        row_add1.addWidget(self.sp_y)

        # Nút lấy tọa độ
        self.btn_pick_coord = QPushButton("🎯 Lấy tọa độ (F7)", tab)
        self.btn_pick_coord.setStyleSheet("background-color: #f0fdf4; border: 1px solid #86efac; color: #166534; font-weight: 500;")
        self.btn_pick_coord.clicked.connect(self.on_pick_coordinate_clicked)
        row_add1.addWidget(self.btn_pick_coord)

        # Ô phím tắt / văn bản
        self.lbl_param_text = QLabel("Phím / Văn bản:", tab)
        row_add1.addWidget(self.lbl_param_text)
        self.txt_param_text = QLineEdit(tab)
        self.txt_param_text.setPlaceholderText("Ví dụ: alt+tab hoặc enter")
        row_add1.addWidget(self.txt_param_text)

        grp_layout.addLayout(row_add1)

        row_add2 = QHBoxLayout()
        row_add2.setSpacing(6)

        row_add2.addWidget(QLabel("Chờ sau bước (giây):", tab))
        self.sp_delay = QDoubleSpinBox(tab)
        self.sp_delay.setRange(0.0, 60.0)
        self.sp_delay.setSingleStep(0.2)
        self.sp_delay.setValue(0.5)
        row_add2.addWidget(self.sp_delay)

        row_add2.addWidget(QLabel("Ghi chú:", tab))
        self.txt_note = QLineEdit(tab)
        self.txt_note.setPlaceholderText("Ghi chú gợi nhớ bước này...")
        row_add2.addWidget(self.txt_note)

        self.btn_add_step = QPushButton("➕ Thêm bước", tab)
        self.btn_add_step.setStyleSheet("background-color: #f0fdf4; border: 1px solid #4ade80; color: #15803d; font-weight: bold; padding: 5px 16px;")
        self.btn_add_step.clicked.connect(self.on_add_step_clicked)
        row_add2.addWidget(self.btn_add_step)

        grp_layout.addLayout(row_add2)
        layout.addWidget(grp_add)

        # Thanh chạy kịch bản & Nhật ký tiến trình
        row_run = QHBoxLayout()
        row_run.setSpacing(10)

        self.btn_run_macro = QPushButton("▶️ CHẠY KỊCH BẢN (F6)", tab)
        self.btn_run_macro.setObjectName("btnRunMacro")
        self.btn_run_macro.clicked.connect(self.on_run_macro_clicked)
        row_run.addWidget(self.btn_run_macro)

        self.btn_stop_macro = QPushButton("⏹️ DỪNG LẠI (ESC)", tab)
        self.btn_stop_macro.setObjectName("btnStopMacro")
        self.btn_stop_macro.clicked.connect(self.on_stop_macro_clicked)
        self.btn_stop_macro.setEnabled(False)
        row_run.addWidget(self.btn_stop_macro)

        self.lbl_macro_status = QLabel("Sẵn sàng.", tab)
        self.lbl_macro_status.setFont(QFont("Segoe UI", 10))
        self.lbl_macro_status.setStyleSheet("color: #1f2937; padding-left: 8px;")
        row_run.addWidget(self.lbl_macro_status)

        row_run.addStretch()
        layout.addLayout(row_run)

        # Cập nhật trạng thái hiển thị của các ô tham số theo loại hành động
        self.on_action_type_changed(0)

    # =========================================================================
    # LOGIC ĐIỀU KHIỂN & BẮT PHÍM TẮT TOÀN CỤC
    # =========================================================================
    def init_global_hotkeys(self):
        """Khởi chạy lắng nghe phím tắt F6, F7, ESC toàn cục."""
        self.hotkey_thread = macro_engine.GlobalHotkeyListener()
        self.hotkey_thread.f6_pressed.connect(self.on_run_macro_clicked)
        self.hotkey_thread.f7_pressed.connect(self.on_hotkey_f7)
        self.hotkey_thread.esc_pressed.connect(self.on_stop_macro_clicked)
        self.hotkey_thread.start()

    def closeEvent(self, event):
        """Dọn dẹp tiến trình khi đóng ứng dụng."""
        if hasattr(self, "hotkey_thread") and self.hotkey_thread:
            self.hotkey_thread.stop()
        if self.macro_runner and self.macro_runner.isRunning():
            self.macro_runner.stop()
        event.accept()

    def on_hotkey_f7(self):
        """Bắt tọa độ chuột ngay tại vị trí hiện tại khi nhấn F7."""
        pos = pyautogui.position()
        self.sp_x.setValue(pos.x)
        self.sp_y.setValue(pos.y)
        self.lbl_macro_status.setText(f"🎯 Đã lấy tọa độ chuột: X={pos.x}, Y={pos.y}")

    def on_pick_coordinate_clicked(self):
        """Nhấp nút lấy tọa độ: lấy vị trí chuột hiện tại."""
        pos = pyautogui.position()
        self.sp_x.setValue(pos.x)
        self.sp_y.setValue(pos.y)
        self.lbl_macro_status.setText(f"🎯 Đã bắt tọa độ: ({pos.x}, {pos.y}). Bạn cũng có thể rê chuột và nhấn F7 bất kỳ lúc nào!")

    def on_action_type_changed(self, index):
        """Ẩn/hiện các ô tham số tương ứng theo loại hành động được chọn."""
        act_id = self.cb_action_type.currentData()
        is_mouse = act_id in (ActionType.CLICK_LEFT, ActionType.CLICK_RIGHT, ActionType.CLICK_DOUBLE, ActionType.MOVE_MOUSE)
        is_key_or_text = act_id in (ActionType.HOTKEY, ActionType.TYPE_TEXT)

        self.lbl_x.setVisible(is_mouse)
        self.sp_x.setVisible(is_mouse)
        self.lbl_y.setVisible(is_mouse)
        self.sp_y.setVisible(is_mouse)
        self.btn_pick_coord.setVisible(is_mouse)

        self.lbl_param_text.setVisible(is_key_or_text)
        self.txt_param_text.setVisible(is_key_or_text)
        if act_id == ActionType.HOTKEY:
            self.lbl_param_text.setText("Phím tắt:")
            self.txt_param_text.setPlaceholderText("alt+tab, enter, ctrl+v, ...")
        elif act_id == ActionType.TYPE_TEXT:
            self.lbl_param_text.setText("Văn bản:")
            self.txt_param_text.setPlaceholderText("Nhập nội dung cần gõ...")

    def refresh_macro_table(self):
        """Làm mới dữ liệu trong bảng kịch bản."""
        self.tbl_macro.setRowCount(len(self.macro_actions))
        for r, action in enumerate(self.macro_actions):
            self.tbl_macro.setItem(r, 0, QTableWidgetItem(str(r + 1)))
            self.tbl_macro.setItem(r, 1, QTableWidgetItem(ACTION_NAMES.get(action.action_type, action.action_type)))
            self.tbl_macro.setItem(r, 2, QTableWidgetItem(action.get_details_string()))
            self.tbl_macro.setItem(r, 3, QTableWidgetItem(f"{action.delay_after}s"))
            self.tbl_macro.setItem(r, 4, QTableWidgetItem(action.note))

    def on_add_step_clicked(self):
        """Thêm một bước mới vào danh sách."""
        act_id = self.cb_action_type.currentData()
        params = {}
        if act_id in (ActionType.CLICK_LEFT, ActionType.CLICK_RIGHT, ActionType.CLICK_DOUBLE, ActionType.MOVE_MOUSE):
            params["x"] = self.sp_x.value()
            params["y"] = self.sp_y.value()
        elif act_id == ActionType.HOTKEY:
            params["keys"] = self.txt_param_text.text().strip() or "enter"
        elif act_id == ActionType.TYPE_TEXT:
            params["text"] = self.txt_param_text.text()
        elif act_id == ActionType.WAIT:
            params["seconds"] = self.sp_delay.value()

        delay = self.sp_delay.value()
        note = self.txt_note.text().strip()

        action = MacroAction(act_id, params, delay, note)
        self.macro_actions.append(action)
        self.refresh_macro_table()
        self.tbl_macro.selectRow(len(self.macro_actions) - 1)
        self.lbl_macro_status.setText(f"Đã thêm bước {len(self.macro_actions)}.")

    def on_macro_move_up(self):
        row = self.tbl_macro.currentRow()
        if row > 0:
            self.macro_actions[row], self.macro_actions[row - 1] = self.macro_actions[row - 1], self.macro_actions[row]
            self.refresh_macro_table()
            self.tbl_macro.selectRow(row - 1)

    def on_macro_move_down(self):
        row = self.tbl_macro.currentRow()
        if 0 <= row < len(self.macro_actions) - 1:
            self.macro_actions[row], self.macro_actions[row + 1] = self.macro_actions[row + 1], self.macro_actions[row]
            self.refresh_macro_table()
            self.tbl_macro.selectRow(row + 1)

    def on_macro_delete_step(self):
        row = self.tbl_macro.currentRow()
        if 0 <= row < len(self.macro_actions):
            self.macro_actions.pop(row)
            self.refresh_macro_table()

    def on_macro_clear_all(self):
        if self.macro_actions:
            self.macro_actions.clear()
            self.refresh_macro_table()
            self.lbl_macro_status.setText("Đã xóa toàn bộ kịch bản.")

    def on_macro_load_sample(self):
        self.macro_actions = macro_engine.get_default_sample_macro()
        self.refresh_macro_table()
        self.lbl_macro_status.setText("Đã nạp kịch bản mẫu.")

    def on_macro_save_file(self):
        path, _ = QFileDialog.getSaveFileName(self, "Lưu kịch bản Macro", "kich_ban_macro.json", "JSON Files (*.json)")
        if path:
            if macro_engine.save_macro_to_file(path, self.macro_actions):
                self.lbl_macro_status.setText(f"Đã lưu kịch bản vào: {os.path.basename(path)}")

    def on_macro_load_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Mở kịch bản Macro", "", "JSON Files (*.json)")
        if path:
            actions = macro_engine.load_macro_from_file(path)
            if actions:
                self.macro_actions = actions
                self.refresh_macro_table()
                self.lbl_macro_status.setText(f"Đã nạp kịch bản từ: {os.path.basename(path)}")

    def on_run_macro_clicked(self):
        """Bắt đầu chạy kịch bản tự động."""
        if not self.macro_actions:
            self.lbl_macro_status.setText("Chưa có hành động nào trong kịch bản!")
            return

        context = {
            "iid_formatted": self.licensing_info.get("iid_formatted", ""),
            "region": self.current_region_key,
            "activate_func": self.on_activate_clicked
        }

        self.btn_run_macro.setEnabled(False)
        self.btn_stop_macro.setEnabled(True)
        self.lbl_macro_status.setText("Đang chuẩn bị chạy kịch bản... (Bấm ESC để dừng)")

        self.macro_runner = macro_engine.MacroRunner(self.macro_actions, context)
        self.macro_runner.step_started.connect(self.on_macro_step_started)
        self.macro_runner.log_message.connect(lambda msg: self.lbl_macro_status.setText(msg))
        self.macro_runner.finished.connect(self.on_macro_finished)
        self.macro_runner.start()

    def on_macro_step_started(self, step_num, desc):
        row = step_num - 1
        if 0 <= row < self.tbl_macro.rowCount():
            self.tbl_macro.selectRow(row)

    def on_stop_macro_clicked(self):
        """Dừng kịch bản ngay lập tức."""
        if self.macro_runner and self.macro_runner.isRunning():
            self.macro_runner.stop()
            self.lbl_macro_status.setText("Đã gửi lệnh dừng khẩn cấp (ESC)!")

    def on_macro_finished(self, success, msg):
        self.btn_run_macro.setEnabled(True)
        self.btn_stop_macro.setEnabled(False)
        self.lbl_macro_status.setText(msg)

    # =========================================================================
    # LOGIC KÍCH HOẠT WINDOWS (TAB 1)
    # =========================================================================
    def update_header_text(self):
        comp = self.licensing_info.get("computer_name", "WINDOWS-PC")
        prod = self.licensing_info.get("product_name", "Windows(R), Professional edition")
        key = self.licensing_info.get("partial_key", "")
        key_str = f"key ...{key}" if key else "key chưa cài"
        channel = self.licensing_info.get("channel", "Retail")
        region_str = f"Vùng: {self.current_region_key}"
        is_act = self.licensing_info.get("is_activated", False)
        status_str = "đã kích hoạt" if is_act else "chưa kích hoạt"

        header_text = f"{comp} | {prod} | {key_str} | kênh {channel} | {region_str} | {status_str}"
        self.lbl_header.setText(header_text)

    def update_region_hotline_label(self):
        reg_info = activation_backend.REGIONS.get(self.current_region_key, activation_backend.REGIONS["China"])
        hotline = reg_info.get("toll", "")
        self.lbl_region_hotline.setText(f"Tổng đài MS: {hotline}")

    def on_region_changed(self, index):
        self.current_region_key = self.cb_region.currentData() or "China"
        reg_info = activation_backend.REGIONS.get(self.current_region_key, {})
        geoid = reg_info.get("geoid", 45)
        activation_backend.set_windows_geoid(geoid)
        
        self.update_header_text()
        self.update_region_hotline_label()
        self.lbl_copy_status.setText(f"Đã chọn Vùng: {self.current_region_key}.")

    def on_slui4_clicked(self):
        reg_info = activation_backend.REGIONS.get(self.current_region_key, {})
        geoid = reg_info.get("geoid", 45)
        success = activation_backend.open_slui_4(geoid)
        if success:
            self.lbl_copy_status.setText(f"Đã mở slui 4 (Vùng: {self.current_region_key}).")
        else:
            self.lbl_copy_status.setText("Không thể mở slui.exe.")

    def auto_copy_on_startup(self):
        formatted_iid = self.licensing_info.get("iid_formatted", "")
        if formatted_iid:
            clipboard = QApplication.clipboard()
            clipboard.setText(formatted_iid)
            self.lbl_copy_status.setText("Đã tự copy Installation ID (theo nhóm).")
        self.txt_iid.setFocus()
        self.txt_iid.selectAll()

    def on_copy_group_clicked(self):
        formatted_iid = self.licensing_info.get("iid_formatted", "")
        if formatted_iid:
            clipboard = QApplication.clipboard()
            clipboard.setText(formatted_iid)
            self.lbl_copy_status.setText("Đã copy Installation ID (theo nhóm).")

    def on_copy_raw_clicked(self):
        raw_iid = self.licensing_info.get("iid_raw", "")
        if raw_iid:
            clipboard = QApplication.clipboard()
            clipboard.setText(raw_iid)
            self.lbl_copy_status.setText("Đã copy Installation ID (liền, chỉ số).")

    def on_copy_with_region_clicked(self):
        formatted_iid = self.licensing_info.get("iid_formatted", "")
        if formatted_iid:
            text = f"Vùng: {self.current_region_key}\nInstallation ID: {formatted_iid}"
            clipboard = QApplication.clipboard()
            clipboard.setText(text)
            self.lbl_copy_status.setText(f"Đã copy kèm Vùng ({self.current_region_key}).")

    def on_reload_clicked(self):
        self.init_data()
        self.txt_iid.setText(self.licensing_info.get("iid_formatted", ""))
        self.update_header_text()
        
        formatted_iid = self.licensing_info.get("iid_formatted", "")
        if formatted_iid:
            clipboard = QApplication.clipboard()
            clipboard.setText(formatted_iid)
            self.lbl_copy_status.setText("Đã tự copy Installation ID (theo nhóm).")
        self.txt_iid.setFocus()
        self.txt_iid.selectAll()

    def on_cid_text_changed(self, text):
        digits = re.sub(r"\D", "", text)
        count = len(digits)
        self.lbl_counter.setText(f"{count} / 48 chữ số")

        if count == 48:
            self.lbl_counter.setStyleSheet("color: #1b7340; font-weight: bold;")
        elif count > 48:
            self.lbl_counter.setStyleSheet("color: #dc2626; font-weight: bold;")
        else:
            self.lbl_counter.setStyleSheet("color: #6b7280;")

    def on_activate_clicked(self):
        cid_text = self.txt_cid.text().strip()
        digits = re.sub(r"\D", "", cid_text)

        if len(digits) != 48:
            self.lbl_result.setStyleSheet("color: #dc2626;")
            self.lbl_result.setText(f"Vui lòng nhập đủ 48 chữ số của Confirmation ID (hiện có {len(digits)} chữ số).")
            return

        self.btn_activate.setEnabled(False)
        self.lbl_result.setStyleSheet("color: #2563eb;")
        self.lbl_result.setText("Đang gửi Confirmation ID tới hệ thống để kích hoạt...")

        self.worker = ActivationWorker(digits, self.licensing_info.get("iid_raw", ""))
        self.worker.finished.connect(self.on_activation_finished)
        self.worker.start()

    def on_activation_finished(self, success, message):
        self.btn_activate.setEnabled(True)
        comp = self.licensing_info.get("computer_name", "WINDOWS-PC")
        key = self.licensing_info.get("partial_key", "")
        key_str = f"key ...{key}" if key else ""
        channel = self.licensing_info.get("channel", "Retail")
        region_str = f"vùng {self.current_region_key}"

        if success:
            self.lbl_result.setStyleSheet("color: #1b7340;")
            details = ", ".join(filter(None, [comp, key_str, f"kênh {channel}", region_str]))
            self.lbl_result.setText(f"ĐÃ KÍCH HOẠT THÀNH CÔNG ({details}).")
            self.licensing_info["is_activated"] = True
            self.update_header_text()
        else:
            self.lbl_result.setStyleSheet("color: #dc2626;")
            self.lbl_result.setText(f"KÍCH HOẠT THẤT BẠI: {message}")


def main():
    if hasattr(Qt.ApplicationAttribute, "AA_EnableHighDpiScaling"):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
    if hasattr(Qt.ApplicationAttribute, "AA_UseHighDpiPixmaps"):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    window = PhoneActivationApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
