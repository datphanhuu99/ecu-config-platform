# Frontend Architecture & Data Flow

Tài liệu này mô tả kiến trúc kỹ thuật của Frontend (React/Vite) trong nền tảng ECU Config Platform, bao gồm ranh giới hệ thống, chiến lược quản lý trạng thái, và các luồng tương tác với Backend.

## 1. System Boundaries (Ranh giới hệ thống)

Frontend chịu trách nhiệm:
- Hiển thị UI/UX cho người dùng (Dashboard, cấu hình lệnh TX/RX).
- Quản lý form state và validate dữ liệu (sử dụng `zod`).
- Trình diễn dữ liệu telemetry thời gian thực (Real-time logs) qua WebSocket.
- Lưu trữ các cấu hình tĩnh ở mức local (`localStorage`) như cấu hình Theme (Dark/Light) và lịch sử cổng COM.

Frontend KHÔNG chịu trách nhiệm:
- Giao tiếp trực tiếp với phần cứng (UART/ECU).
- Chạy các luồng ngầm (background jobs) nặng hoặc tự phán đoán kết quả (Mocking).
- Phân quyền người dùng (hiện tại hệ thống chưa yêu cầu Auth).

---

## 2. High-level Architecture

```mermaid
flowchart TD
    subgraph UI [React UI Components]
        Pages["Pages (Dashboard, TX/RX Config)"]
        Forms["Form Components"]
        Logs["Realtime Log Viewer"]
    end

    subgraph State [State Management]
        EcuCtx["EcuConnectionContext (Global)"]
        LocalState["Local Component State"]
    end

    subgraph Hooks [Custom Hooks]
        UseEcu["useEcuConnection()"]
        UseWS["useWebSocket()"]
    end

    subgraph API [API Layer]
        Http["httpClient (Axios wrapper)"]
        Zod["Zod Validation Schemas"]
    end

    Pages --> Forms
    Pages --> Logs
    Forms --> Zod
    Pages --> EcuCtx
    EcuCtx --> UseEcu
    Logs --> UseWS
    UseEcu --> Http
    UseWS --> |"ws://backend..."| BE_WS["Backend WebSocket"]
    Http --> |"http://backend..."| BE_REST["Backend REST API"]
```

---

## 3. Quản lý trạng thái (State Management)

Dự án tuân theo triết lý **"Giữ state cục bộ nhất có thể"**, tuyệt đối không lạm dụng Global State (không dùng Redux hay Zustand).

- **Global State duy nhất**: Trạng thái kết nối với phần cứng ECU (`EcuConnectionContext`) được bọc ở mức root (`main.tsx`). Việc này đảm bảo toàn bộ ứng dụng chỉ có **một nguồn sự thật duy nhất** về việc mạch ECU có đang kết nối hay không, tránh tình trạng nhiều component tự poll API riêng lẻ làm sai lệch trạng thái.
- **Local State**: Các state đóng/mở dropdown, tooltip, gập/mở khối (collapsed) được giữ nguyên trong chính component đó (`useState`).
- **Form State**: Sử dụng Controlled Components thuần túy, không dùng thư viện như `react-hook-form`. Mục tiêu là để dễ dàng bắt các logic ràng buộc động (ví dụ: `maxValue` của 1 input phụ thuộc vào 1 input `size` khác).

---

## 4. Các luồng nghiệp vụ chính (Sequence Diagrams)

### Flow 1: Validate & Submit Config
**Mục đích:** Luồng kiểm tra tính hợp lệ của form (bằng Zod) trước khi gửi Request.

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant C as UI Component
    participant Z as Zod Schema
    participant A as API Client
    participant B as Backend REST

    U->>C: Nhập dữ liệu và ấn "Send / Save"
    C->>Z: safeParse(payload)
    alt Invalid
        Z-->>C: Trả về Error Issues
        C-->>U: Hiển thị Toast Warning (Dừng gọi API)
    else Valid
        Z-->>C: Trả về dữ liệu chuẩn hóa
        opt Action nguy hiểm
            C->>U: Hiển thị Confirm Dialog
            U->>C: Bấm "Đồng ý"
        end
        C->>A: POST / PUT / DELETE
        A->>B: HTTP Request
        B-->>A: 200 OK / Lỗi từ Backend
        A-->>C: Response
        C-->>U: Hiển thị Toast Success / Error
    end
```

### Flow 2: Realtime Log Stream (WebSocket)
**Mục đích:** Luồng kết nối và cập nhật log console trên giao diện Dashboard theo thời gian thực, không gây giật lag.

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant C as ConsoleLog Component
    participant W as useWebSocket Hook
    participant B as Backend WS Broadcaster

    U->>C: Mở trang Dashboard
    C->>W: Component Mount
    W->>B: Gửi Handshake (ws://...)
    B-->>W: Gửi Snapshot ban đầu (200 logs cũ)
    W-->>C: Render danh sách log lịch sử
    
    loop Liên tục
        B-->>W: Push Entry mới (RX/TX frame)
        W-->>C: Append Entry mới vào cuối danh sách
    end
    
    U->>C: Chuyển sang trang khác
    C->>W: Component Unmount (Cleanup)
    W->>B: Ngắt kết nối WebSocket
```

---

## 5. Design Decisions (Quyết định thiết kế)

1. **Dùng Zod thay vì Yup**: 
   - Lý do: Zod có khả năng suy diễn trực tiếp ra TypeScript type (`z.infer<typeof schema>`). Đảm bảo 100% đồng bộ giữa Type và Schema validation mà không cần phải khai báo tay hai lần. Mọi schema được lưu tách biệt tại `src/validations/`.
2. **Không làm "Mock Mode" trên UI**: 
   - Giao diện không giả lập độ trễ, không tự sinh thông báo "ECU Ready". Mọi trạng thái thành công/thất bại và mọi bản tin log đều là **dữ liệu thực nhận từ Backend**. Nếu người dùng không có board mạch thật, họ phải dùng công cụ giả lập cổng COM ảo.
3. **Quản lý CSS Modules tập trung**: 
   - Không đặt file `.module.scss` nằm cạnh file `.tsx` (Co-location). Thay vào đó, tất cả phải gom vào thư mục `assets/styles/`. 
   - Lý do: Tối đa hóa khả năng tái sử dụng (Shared Styles) và đồng bộ dễ dàng hơn với Design Token hệ thống (Dark/Light mode).
