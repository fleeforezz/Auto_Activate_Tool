"""
macro_engine.py
Module quản lý và thực thi chuỗi hành động tự động hóa (Macro Automation):
- Di chuyển chuột, click chuột (trái, phải, đúp).
- Sao chép (Ctrl+C), Dán (Ctrl+V), dán Installation ID, dán Confirmation ID.
- Gõ văn bản, gửi phím tắt (Alt+Tab, Enter, Tab, Esc,...).
- Thời gian chờ (Delay), dừng khẩn cấp (ESC hoặc kéo chuột ra góc màn hình).
- Lắng nghe phím tắt toàn cục (F6: Chạy, F7: Bắt tọa độ, ESC: Dừng).
- Lưu và tải kịch bản dạng JSON.
"""

import os
import sys
import time
import json
import pyautogui
from PyQt6.QtCore import QThread, pyqtSignal

# Đặt Failsafe an toàn cho pyautogui (kéo chuột về 4 góc màn hình sẽ lập tức dừng)
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.05


class ActionType:
    CLICK_LEFT = "CLICK_LEFT"
    CLICK_RIGHT = "CLICK_RIGHT"
    CLICK_DOUBLE = "CLICK_DOUBLE"
    MOVE_MOUSE = "MOVE_MOUSE"
    PASTE_IID = "PASTE_IID"
    PASTE_IID_REGION = "PASTE_IID_REGION"
    COPY = "COPY"
    PASTE = "PASTE"
    HOTKEY = "HOTKEY"
    TYPE_TEXT = "TYPE_TEXT"
    WAIT = "WAIT"
    CLICK_ACTIVATE = "CLICK_ACTIVATE"


ACTION_NAMES = {
    ActionType.CLICK_LEFT: "Click chuột trái",
    ActionType.CLICK_RIGHT: "Click chuột phải",
    ActionType.CLICK_DOUBLE: "Click đúp chuột",
    ActionType.MOVE_MOUSE: "Di chuyển chuột",
    ActionType.PASTE_IID: "Dán Installation ID",
    ActionType.PASTE_IID_REGION: "Dán IID kèm Vùng",
    ActionType.COPY: "Sao chép (Ctrl + C)",
    ActionType.PASTE: "Dán (Ctrl + V)",
    ActionType.HOTKEY: "Nhấn phím / Phím tắt",
    ActionType.TYPE_TEXT: "Gõ văn bản",
    ActionType.WAIT: "Thời gian chờ (Delay)",
    ActionType.CLICK_ACTIVATE: "Bấm nút Kích hoạt"
}


class MacroAction:
    def __init__(self, action_type, params=None, delay_after=0.5, note=""):
        self.action_type = action_type
        self.params = params or {}
        self.delay_after = float(delay_after)
        self.note = note

    def to_dict(self):
        return {
            "action_type": self.action_type,
            "params": self.params,
            "delay_after": self.delay_after,
            "note": self.note
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            action_type=d.get("action_type", ActionType.WAIT),
            params=d.get("params", {}),
            delay_after=d.get("delay_after", 0.5),
            note=d.get("note", "")
        )

    def get_details_string(self):
        """Trả về chuỗi mô tả ngắn gọn cho cột Chi tiết trong bảng."""
        t = self.action_type
        p = self.params
        if t in (ActionType.CLICK_LEFT, ActionType.CLICK_RIGHT, ActionType.CLICK_DOUBLE):
            x = p.get("x", 0)
            y = p.get("y", 0)
            btn = "Trái" if t == ActionType.CLICK_LEFT else ("Phải" if t == ActionType.CLICK_RIGHT else "Đúp")
            return f"Tọa độ ({x}, {y}) - Nút {btn}"
        elif t == ActionType.MOVE_MOUSE:
            return f"Di tới ({p.get('x', 0)}, {p.get('y', 0)})"
        elif t == ActionType.PASTE_IID:
            return "Dán dãy IID"
        elif t == ActionType.PASTE_IID_REGION:
            return "Dán Vùng + IID"
        elif t == ActionType.COPY:
            return "Ctrl + C"
        elif t == ActionType.PASTE:
            return "Ctrl + V"
        elif t == ActionType.HOTKEY:
            return f"Phím: {p.get('keys', 'Enter')}"
        elif t == ActionType.TYPE_TEXT:
            text = p.get("text", "")
            return f"Văn bản: '{text[:25]}...'" if len(text) > 25 else f"Văn bản: '{text}'"
        elif t == ActionType.WAIT:
            return f"Chờ {p.get('seconds', self.delay_after)}s"
        elif t == ActionType.CLICK_ACTIVATE:
            return "Kích hoạt trên ứng dụng"
        return ""


class MacroRunner(QThread):
    """Luồng phụ thực thi chuỗi hành động tuần tự."""
    step_started = pyqtSignal(int, str)
    log_message = pyqtSignal(str)
    finished = pyqtSignal(bool, str)

    def __init__(self, actions, context=None):
        super().__init__()
        self.actions = actions
        self.context = context or {}
        self.is_stopped = False

    def stop(self):
        self.is_stopped = True

    def run(self):
        total = len(self.actions)
        if total == 0:
            self.finished.emit(True, "Kịch bản chưa có hành động nào.")
            return

        self.log_message.emit(f"🚀 Bắt đầu thực thi kịch bản ({total} bước)...")
        time.sleep(0.5)

        for idx, action in enumerate(self.actions):
            if self.is_stopped:
                self.log_message.emit("🛑 Kịch bản đã bị dừng bởi người dùng.")
                self.finished.emit(False, "Đã dừng kịch bản.")
                return

            t = action.action_type
            p = action.params
            name = ACTION_NAMES.get(t, t)
            details = action.get_details_string()
            msg = f"Bước {idx+1}/{total}: {name} [{details}]"
            self.step_started.emit(idx + 1, msg)
            self.log_message.emit(msg)

            try:
                if t == ActionType.CLICK_LEFT:
                    x = int(p.get("x", 0))
                    y = int(p.get("y", 0))
                    pyautogui.click(x, y, button="left")

                elif t == ActionType.CLICK_RIGHT:
                    x = int(p.get("x", 0))
                    y = int(p.get("y", 0))
                    pyautogui.click(x, y, button="right")

                elif t == ActionType.CLICK_DOUBLE:
                    x = int(p.get("x", 0))
                    y = int(p.get("y", 0))
                    pyautogui.doubleClick(x, y)

                elif t == ActionType.MOVE_MOUSE:
                    x = int(p.get("x", 0))
                    y = int(p.get("y", 0))
                    pyautogui.moveTo(x, y, duration=0.2)

                elif t == ActionType.PASTE_IID:
                    iid = self.context.get("iid_formatted", "")
                    if iid:
                        import pyperclip
                        pyperclip.copy(iid)
                        time.sleep(0.08)
                        pyautogui.hotkey("ctrl", "v")

                elif t == ActionType.PASTE_IID_REGION:
                    iid = self.context.get("iid_formatted", "")
                    region = self.context.get("region", "China")
                    text = f"Vùng: {region}\nInstallation ID: {iid}"
                    import pyperclip
                    pyperclip.copy(text)
                    time.sleep(0.08)
                    pyautogui.hotkey("ctrl", "v")

                elif t == ActionType.COPY:
                    pyautogui.hotkey("ctrl", "c")

                elif t == ActionType.PASTE:
                    pyautogui.hotkey("ctrl", "v")

                elif t == ActionType.HOTKEY:
                    keys_str = p.get("keys", "enter").strip().lower()
                    key_list = [k.strip() for k in keys_str.split("+") if k.strip()]
                    if key_list:
                        pyautogui.hotkey(*key_list)

                elif t == ActionType.TYPE_TEXT:
                    text = p.get("text", "")
                    if text:
                        import pyperclip
                        pyperclip.copy(text)
                        time.sleep(0.05)
                        pyautogui.hotkey("ctrl", "v")

                elif t == ActionType.WAIT:
                    wait_sec = float(p.get("seconds", action.delay_after))
                    time.sleep(wait_sec)

                elif t == ActionType.CLICK_ACTIVATE:
                    activate_func = self.context.get("activate_func")
                    if activate_func:
                        activate_func()

                # Thời gian chờ sau mỗi bước
                if action.delay_after > 0:
                    time.sleep(action.delay_after)

            except Exception as e:
                err_msg = f"❌ Lỗi ở bước {idx+1}: {e}"
                self.log_message.emit(err_msg)
                self.finished.emit(False, err_msg)
                return

        self.log_message.emit("✅ Hoàn tất toàn bộ kịch bản tự động thành công!")
        self.finished.emit(True, "Đã hoàn thành toàn bộ kịch bản!")


class MouseCoordinatePicker(QThread):
    """Luồng phụ theo dõi tọa độ chuột thời gian thực khi người dùng cần bắt tọa độ."""
    coord_updated = pyqtSignal(int, int)

    def __init__(self):
        super().__init__()
        self.is_running = True

    def stop(self):
        self.is_running = False

    def run(self):
        while self.is_running:
            pos = pyautogui.position()
            self.coord_updated.emit(pos.x, pos.y)
            time.sleep(0.05)


class GlobalHotkeyListener(QThread):
    """Lắng nghe phím tắt toàn cục trong hệ điều hành (F6, F7, ESC)."""
    f6_pressed = pyqtSignal()
    f7_pressed = pyqtSignal()
    esc_pressed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.is_running = True
        self.listener = None

    def stop(self):
        self.is_running = False
        if self.listener:
            try:
                self.listener.stop()
            except Exception:
                pass

    def run(self):
        try:
            from pynput import keyboard

            def on_press(key):
                if not self.is_running:
                    return False
                try:
                    if key == keyboard.Key.f6:
                        self.f6_pressed.emit()
                    elif key == keyboard.Key.f7:
                        self.f7_pressed.emit()
                    elif key == keyboard.Key.esc:
                        self.esc_pressed.emit()
                except Exception:
                    pass

            with keyboard.Listener(on_press=on_press) as listener:
                self.listener = listener
                listener.join()
        except Exception:
            pass


def save_macro_to_file(file_path: str, actions: list[MacroAction]) -> bool:
    """Lưu danh sách hành động ra file JSON."""
    try:
        data = [a.to_dict() for a in actions]
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def load_macro_from_file(file_path: str) -> list[MacroAction]:
    """Tải danh sách hành động từ file JSON."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [MacroAction.from_dict(d) for d in data]
    except Exception:
        return []


def get_default_sample_macro() -> list[MacroAction]:
    """Kịch bản mẫu: Chuyển cửa sổ (Alt+Tab) -> Dán IID -> Enter -> Đợi 3s -> Copy."""
    return [
        MacroAction(ActionType.HOTKEY, {"keys": "alt+tab"}, delay_after=0.8, note="Chuyển sang Zalo/Trình duyệt"),
        MacroAction(ActionType.PASTE_IID_REGION, delay_after=0.5, note="Dán Vùng + IID"),
        MacroAction(ActionType.HOTKEY, {"keys": "enter"}, delay_after=1.0, note="Bấm Enter gửi tin"),
        MacroAction(ActionType.WAIT, {"seconds": 3.0}, delay_after=0.5, note="Đợi nhận phản hồi CID")
    ]
