# Công cụ Kích hoạt Windows & Tự động hóa Macro (Phone Activation & Macro Automation)

Ứng dụng Portable bằng Python (PyQt6 + PyAutoGUI + PyInstaller) chạy độc lập dạng `.exe`, **hoàn toàn không cần cài đặt Python trên máy khách**.

---

## 🌟 Tính năng chính

### 1. Tab 1: Kích hoạt Windows qua điện thoại (Phone Activation)
- Nhận diện bản quyền Windows, key, kênh phân phối (`Retail`, `Volume`,...).
- Tự động lấy **Installation ID** (63 chữ số) và tự động sao chép vào Clipboard.
- Đặt mặc định **Vùng kích hoạt: China (Trung Quốc)** (GeoID = 45), hotline `400 820 3800`.
- Nút **`Copy (+ Vùng)`**: Copy cả Vùng và dãy IID để gửi Zalo/Telegram/Email cho đối tác.
- Nút **`Mở slui 4`**: Tự động mở giao diện Phone Activation gốc của Windows đã chọn sẵn China.
- Ô nhập **Confirmation ID** với bộ đếm thông minh `48 / 48 chữ số`.
- Nút **`Kích hoạt`**: Nạp mã vào Windows chạy trên luồng riêng mượt mà.

### 2. Tab 2: Tự động hóa Macro (Chuỗi hành động do bạn tự điều khiển)
- Tự do thiết lập chuỗi hành động mô phỏng người dùng:
  - **Di chuột** và **Click chuột** (Trái / Phải / Đúp) tại tọa độ (X, Y).
  - **Tự động bắt tọa độ (F7)**: Chỉ cần rê chuột đến nút/ô mong muốn rồi bấm F7, tọa độ tự động điền vào kịch bản!
  - **Dán Installation ID / Dán IID kèm Vùng**.
  - **Sao chép (Ctrl+C), Dán (Ctrl+V)**.
  - **Nhấn phím / Phím tắt** (`alt+tab`, `enter`, `tab`, `esc`...).
  - **Gõ chuỗi văn bản bất kỳ**.
  - **Thời gian chờ (Delay)** giữa các bước.
  - **Tự động bấm Kích hoạt**.
- **Phím tắt toàn cục (Global Hotkeys)**:
  - **`F6`**: Bắt đầu chạy kịch bản tự động.
  - **`F7`**: Bắt tọa độ chuột ngay tại vị trí con trỏ.
  - **`ESC`**: Dừng khẩn cấp mọi hành động.
- Quản lý kịch bản: Thêm, Xóa, Đổi thứ tự (Lên/Xuống), Nạp kịch bản mẫu, Lưu/Mở file `.json`.

---

## 🚀 Cách sử dụng

1. **Gửi cho khách:**
   - Gửi tệp **`KichHoat_Windows.exe`** hoặc tệp nén **`KichHoat_Windows.zip`**.
   - Khách nhấp đúp mở lên là dùng được ngay, không cần cài Python.
2. **Nếu tự chạy từ mã nguồn Python:**
   ```bash
   python main.py
   ```
3. **Đóng gói lại thành file .exe sau khi sửa code:**
   - Nhấp đúp chuột vào **`build_exe.bat`**.
