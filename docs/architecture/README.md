# Kiến trúc Hệ thống (System Architecture)

Tài liệu này mô tả kiến trúc phân lớp của dự án **art_ecu_firmware (UART Terminal Tool)**.

Hệ thống được thiết kế theo mô hình phân tách mối quan tâm (Separation of Concerns), phân tách lớp giao diện người dùng (Presentation TUI) khỏi logic nghiệp vụ giao tiếp cổng nối tiếp và giao thức đóng gói dữ liệu (Business & Protocol Logic).

---

## 1. Sơ đồ khối kiến trúc (Architecture Diagram)

```mermaid
graph TD
    %% Presentation Layer
    subgraph Presentation [Presentation Layer - ui/]
        App[ui/app.py - UARTToolApp]
        TS[ui/terminal_screen.py - TerminalScreen]
        CS[ui/config_screen.py - ConfigScreen]
        CMS[ui/command_manager_screen.py - CommandManagerScreen]
        
        App --> TS
        App --> CS
        App --> CMS
    end

    %% Controller Layer
    subgraph Core [Core Logic & Coordinator Layer]
        Ctrl[uart/controller.py - UARTController]
    end

    %% Protocol & Parsing
    subgraph Protocol [Serialization & Protocol Layer - protocol/]
        FL[protocol/format_loader.py - FormatLoader]
        VM[protocol/value_mapper.py - ValueMapper]
        PK[protocol/packer.py - Packer]
        PS[protocol/parser.py - Parser]
    end

    %% Transport Layer
    subgraph Transport [Transport & Framing Layer - uart/]
        SM[uart/serial_manager.py - SerialManager]
        FC[uart/frame_codec.py - FrameCodec]
        RX[uart/rx_worker.py - RXWorker]
    end

    %% Connections
    App -->|Tương tác duy nhất qua| Ctrl
    
    Ctrl -->|Quản lý| FL
    Ctrl -->|Quản lý| VM
    Ctrl -->|Quản lý| PK
    Ctrl -->|Quản lý| PS
    
    Ctrl -->|Quản lý| SM
    Ctrl -->|Quản lý| FC
    Ctrl -->|Khởi chạy| RX
    
    RX -->|Đọc raw từ| SM
    RX -->|Mở khung gói tin bằng| FC
    RX -->|Kích hoạt callbacks về| Ctrl
```

---

## 2. Chi tiết các lớp thành phần

### Lớp Giao diện (Presentation Layer - `ui/`)
*   **[ui/app.py](file:///home/datphan/job/hoa/ECU_tools/uart_tool/ui/app.py) (`UARTToolApp`):** Điểm khởi chạy giao diện Textual, nhận đầu vào từ bàn phím/chuột của người dùng và hiển thị thông báo. Lớp này đăng ký các callback sự kiện với `UARTController` để cập nhật trạng thái kết nối và log tin nhắn nhận được lên màn hình.
*   **Màn hình chức năng:**
    *   `TerminalScreen`: Hiển thị nhật ký truyền/nhận (TX/RX) dạng text/hex.
    *   `ConfigScreen`: Cho phép cấu hình cổng COM, baudrate, và các tham số giao thức (COBS, Legacy, CRC Type, Endianness).
    *   `CommandManagerScreen`: Quản lý danh sách các lệnh gửi (TX) và tin nhắn nhận (RX) định nghĩa trong YAML.

### Lớp Điều phối (Coordinator Layer - `uart/controller.py`)
*   **`UARTController`:** Lớp quan trọng nhất của hệ thống, đóng vai trò "đầu não" điều phối. Nó khởi tạo và kết nối tất cả các thành phần logic bên dưới. Bằng việc cung cấp một tập các API sạch (`connect`, `disconnect`, `send_text`, `send_command`), lớp này triệt tiêu hoàn toàn sự phụ thuộc trực tiếp của giao diện UI vào chi tiết truyền nhận bytes hay cấu trúc cấu hình YAML.

### Lớp Giao thức & Dịch dữ liệu (Protocol Layer - `protocol/`)
*   **`FormatLoader`:** Đọc và ghi các file cấu hình YAML (`commands.yaml`, `rx_messages.yaml`, `maps.yaml`).
*   **`Packer` / `Parser`:** Đóng gói các kiểu dữ liệu có cấu trúc (`uint8`, `uint16`, `float`...) thành mảng bytes hoặc ngược lại theo định nghĩa trường dữ liệu.
*   **`ValueMapper`:** Ánh xạ các giá trị số thô sang chuỗi mô tả thân thiện (ví dụ: `0` -> `OFF`, `1` -> `ON`) dựa theo enum hoặc bảng map.

### Lớp Vận chuyển & Tạo khung (Transport & Framing Layer - `uart/`)
*   **`SerialManager`:** Quản lý kết nối vật lý với cổng Serial, đọc ghi dữ liệu thô và ghi log tập tin.
*   **`FrameCodec`:** Đảm nhận việc đóng khung dữ liệu truyền đi và gom các byte nhận được thành gói tin hoàn chỉnh. Ở COBS mode, contract F4 là `CMD | OP | PARAM | DATA... | CRC16_CCITT_FALSE_BE`; không có `LEN_BE` hoặc `target_id` trên wire.
*   **`RXWorker`:** Một luồng chạy ngầm độc lập (Thread) chuyên trách việc liên tục đọc dữ liệu từ cổng Serial và đẩy vào bộ giải khung `FrameCodec`.

---

## 3. UART runtime lifecycle

*   `SerialManager` giới hạn mỗi lần đọc ở `0.1` giây và mỗi lần ghi ở `0.5` giây. Hàm gửi trả về
    kết quả rõ ràng; Controller chỉ phát sự kiện `TX` sau khi pyserial xác nhận đã ghi đủ frame.
*   `RXWorker` dùng stop event và các khoảng chờ có thể ngắt, thay vì dựa vào một cờ vòng lặp kết hợp
    với sleep không thể đánh thức.
*   `UARTController` tuần tự hóa connect/disconnect bằng lifecycle lock. Disconnect đóng cổng để giải
    phóng read đang chờ và join worker tối đa `0.5` giây. Một kết nối mới chỉ được mở khi worker cũ đã
    dừng, sau đó luôn dùng một worker mới gắn với transport hiện tại.
*   Các giới hạn trên bảo vệ TUI khỏi write hoặc shutdown vô hạn; chúng không thay đổi framing, CRC,
    byte order hay payload contract với ECU firmware.
