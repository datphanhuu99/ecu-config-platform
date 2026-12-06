# Session Notes - Nhật ký phiên làm việc

## Thông tin chung
*   **Dự án:** art_ecu_firmware (UART Terminal Tool for ECU Communication)
*   **Ngày cập nhật:** 2026-06-20
*   **Trạng thái phiên làm việc hiện tại:** Đã hoàn thành quá trình tái cấu trúc phân tách lớp hệ thống (TUI Presentation & UART/Protocol Coordinator).

---

## 1. Trạng thái dự án & Các công việc đã thực hiện (Current Status & Completed Work)
*   **Tái cấu trúc hệ thống (Refactoring):**
    *   Tạo lớp điều phối trung tâm [uart/controller.py](file:///home/datphan/job/hoa/ECU_tools/uart_tool/uart/controller.py) (`UARTController`) gom toàn bộ logic kết nối UART, quản lý luồng nhận dữ liệu, và gọi các bộ giải mã gói tin, tách biệt hoàn toàn khỏi giao diện đồ họa.
    *   Refactor [ui/app.py](file:///home/datphan/job/hoa/ECU_tools/uart_tool/ui/app.py) (`UARTToolApp`) để giao tiếp thông qua Controller thay vì trực tiếp quản lý các module phần cứng/giao thức riêng lẻ.
    *   Tách biệt liên kết (Decouple) trong [uart/rx_worker.py](file:///home/datphan/job/hoa/ECU_tools/uart_tool/uart/rx_worker.py) để nhận codec từ bên ngoài truyền vào.
    *   Sửa lỗi logic tiềm ẩn sập luồng nhận (`StopIteration` trong mapping dữ liệu nhận) bằng cách lặp an toàn và kiểm tra phần tử.
    *   Ghi nhận log khi có ngoại lệ giải mã COBS thay vì nuốt lỗi im lặng.
*   **Tài liệu hóa (Documentation):**
    *   Bổ sung docstrings tiếng Anh theo chuẩn PEP 257 cho tất cả các file mã nguồn chính.
    *   Khởi tạo file ghi chú phiên làm việc `docs/session_notes.md` (chính là file này).
    *   Sẵn sàng cập nhật tài liệu kiến trúc tại `docs/architecture/README.md`.

---

## 2. Các điểm cần chú ý (Attention Points)
*   Mã nguồn TUI hiện tại giao tiếp gián tiếp qua `self.app.controller` thay vì `self.app`. Tất cả các Screen khi truy cập `format_loader` hay `value_mapper` đều đi qua Controller.
*   Nếu có thêm giao thức đóng gói mới trong tương lai, chỉ cần mở rộng `FrameCodec` và cập nhật cấu hình qua `UARTController.set_protocol_config` mà không cần sửa giao diện.

---

## 3. Các nhiệm vụ tiếp theo (TODOs)
- [ ] Chạy thử nghiệm thực tế công cụ để đảm bảo không phát sinh lỗi hiển thị TUI.
- [ ] Xây dựng bộ test case tự động (Unit test) cho `UARTController` và `FrameCodec` để kiểm tra khả năng đóng/mở gói dữ liệu độc lập không cần UI.
- [ ] Cập nhật tài liệu kiến trúc chính thức cho dự án.

---

## 4. Cập nhật phiên 2026-07-02
*   **UI stability:**
    *   Sửa hướng xử lý `Select` blank value để tránh crash `InvalidSelectValueError: Illegal select value None`
        trên các phiên bản Textual mới.
    *   Giữ đúng giá trị enum `0` khi render `FieldInput`, thay vì xem là giá trị rỗng.
*   **Protocol/type safety:**
    *   Thêm type registry dùng chung cho packer/parser/UI.
    *   `Packer` không còn fallback âm thầm unknown type hoặc out-of-range value về `0`; lỗi được báo lên UI qua
        `UARTController`.
    *   Parser tiếp tục hỗ trợ `bytes` và `array`, nhưng unknown scalar type sẽ fail rõ ràng.
*   **Command Manager:**
    *   Hiển thị tất cả RX variants theo `msg_id` + `payload_len`, bao gồm `STREAM_IMU_DATA`.
    *   Chặn edit trực tiếp schema `array` cho tới khi có editor riêng để tránh ghi hỏng YAML.
*   **Verification:**
    *   Đã thêm `unittest` cho Select blank handling, FrameCodec COBS round-trip, Packer validation, Parser array,
        và FormatLoader RX variant persistence.
*   **Known gaps:**
    *   Chưa test TUI thực tế với terminal/ECU hardware.
    *   Chưa có editor đầy đủ cho RX `array` payload.

---

## 5. Cập nhật phiên 2026-07-13

*   **UART TX reliability:**
    *   Pyserial write có timeout mặc định `0.5` giây và kiểm tra số byte thực sự đã ghi.
    *   Gửi khi disconnected, write timeout, partial write hoặc driver error trả về failure; UI không còn
        ghi nhận `TX/Sent` sai.
*   **RX worker lifecycle:**
    *   Worker dùng stop event với interruptible wait.
    *   Connect/disconnect được tuần tự hóa; disconnect đóng serial và join worker có giới hạn.
    *   Reconnect tạo worker mới và từ chối mở reader thứ hai nếu worker cũ chưa dừng.
*   **Verification:**
    *   Bổ sung regression tests cho write timeout/result contract, TX status, idempotent disconnect,
        immediate reconnect và stale-worker guard.
*   **Known gap:**
*   Chưa xác minh trên ECU/serial loopback thật hoặc tình huống RTS/CTS bị giữ khiến write timeout.

---

## 6. Cập nhật phiên 2026-09-28

*   **F4 UART contract:** Đồng bộ tool theo F4 commit `06ad73d` (`update protocol uart ecu`): COBS raw frame là
    `CMD | OP | PARAM | DATA... | CRC16_CCITT_FALSE_BE`; bỏ `LEN_BE` và wire-level `target_id`.
*   **Power control:** Thêm YAML command/response cho `POWER_CONTROL=0x03`, gồm F4 power/restart và F1 power/restart
    từ các F4 commits `c209d56`, `38928b7`, và `d56ac51`.
*   **Verification gap:** Unit tests xác minh golden vectors và parsing; chưa có ECU F4 hoặc serial loopback để xác
    nhận wiring/baudrate và phản hồi trên phần cứng thực.

---

## 7. Cập nhật phiên 2026-10-03

*   **Light control protocol:** Đồng bộ cấu hình tool theo F4 commit `6464f05` (`feat: add UART-to-CAN light control transactions`):
    *   `formats/commands.yaml`: Bổ sung `LIGHT_CONTROL_GET` (op=1, param=0) và `LIGHT_CONTROL_SET` (op=2, param=0, mask=uint16 big-endian) với `msg_id: 13` (`0x0D`), hỗ trợ 9 kênh đèn (RGB1–3, PATROL, BLINKER1–4, CAM_LED) trong dải `0x0000..0x01FF`.
    *   `formats/rx_messages.yaml`: Bổ sung 3 biến thể phản hồi cho `msg_id: 13`:
        *   `RESP_LIGHT_CONTROL`: payload_len 5 (`op=129`, `param_id=0`, `status=0`, `commanded_mask=uint16 BE`).
        *   `RESP_LIGHT_CONTROL_DETAIL`: payload_len 4 (`op=130`, `param_id=0`, `status=4`, `error_detail` enum 1..6: TX_ERROR, TIMEOUT, REMOTE_INVALID, APPLY_FAILED, MASK_MISMATCH, CAN_RESTART).
        *   `RESP_LIGHT_CONTROL_ERROR`: payload_len 3 (`op=130`, `status` enum cho các lỗi validation và BUSY).
*   **Verification:**
    *   Bổ sung test đóng gói vector và bóc tách các biến thể RX trong `tests/test_protocol.py`.
    *   Bổ sung test round-trip controller trong `tests/test_uart_lifecycle.py`.
    *   Chạy toàn bộ test suite: 33/33 tests pass.
*   **Verification gap:**
    *   Chưa kiểm thử trực tiếp trên phần cứng ECU F4 / CAN bus F1 và terminal TUI thực tế.

---

## 8. Cập nhật phiên 2026-10-04

*   **Command UI input customization:**
    *   `formats/commands.yaml`: Chuyển trường `desired_bitmap` trong `F4_POWER_SET` và `requested_bitmap` trong `F4_RESTART_EXEC` từ dropdown cố định (`enum:`) sang ô nhập tay (`Input`), đưa toàn bộ thông tin ánh xạ bit vào `description`.
    *   Giữ nguyên các trường định danh giao thức cố định (`op`, `param_id`) để đảm bảo không gửi nhầm opcode/param sai giao thức.
*   **Verification:**
    *   Cập nhật `tests/test_protocol.py` để xác nhận các trường trên không còn bị ràng buộc enum và đóng gói nhị phân (Packer) chính xác.
    *   Chạy toàn bộ test suite: 33/33 tests pass.


