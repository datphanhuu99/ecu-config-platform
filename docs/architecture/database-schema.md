# Database Schema

Tài liệu này mô tả cấu trúc dữ liệu vật lý trong PostgreSQL của ECU Config Platform: 7 bảng, quan hệ giữa chúng, các invariant được enforce ở đâu, và cách schema này được dịch thành byte frame khi giao tiếp UART.

Định nghĩa canonical của schema nằm trong SQLModel models: [tx_command.py](../../backend/app/models/tx_command.py) và [rx_command.py](../../backend/app/models/rx_command.py). Tài liệu này giải thích *tại sao* schema có hình dạng như vậy; khi hai bên lệch nhau, model là nguồn chân lý và tài liệu này phải được cập nhật.

## 1. System Boundaries (Ranh giới hệ thống)

Database chịu trách nhiệm:
- Lưu **schema cấu hình** của command: opcode, danh sách payload, thứ tự byte, option cho dropdown, bitfield của RX.
- Là nguồn dữ liệu để backend nạp `rx_registry` vào RAM lúc startup.

Database KHÔNG chịu trách nhiệm:
- Lưu **giá trị** đã gửi/đã nhận. Console log là ring buffer 200 entry trong RAM ([log_buffer.py](../../backend/app/ecu_communication/streaming/log_buffer.py)), mất khi restart process. Lý do: tần suất RX telemetry cao, ghi DB mỗi frame sẽ nghẽn I/O và không có consumer nào cần lịch sử dài hạn.
- Lưu user, session hoặc quyền truy cập. Hệ thống hiện chưa có Authentication.
- Lưu trạng thái kết nối UART. Đây là state của process, không phải dữ liệu bền vững.
- Enforce phần lớn business rule. Xem [mục 5](#5-invariant-nằm-ở-đâu).

## 2. Entity Relationship

Hai nhánh TX và RX hoàn toàn độc lập, không có khóa ngoại nào nối chúng — kể cả khi một RX command là ACK cho một TX command cùng opcode. Việc ghép cặp request/response là suy luận của người đọc console, không phải ràng buộc dữ liệu.

```mermaid
erDiagram
    tx_command ||--o{ tx_payload : "payloads"
    tx_payload ||--o{ tx_payload_option : "options (khi type = SELECT)"

    rx_command ||--o{ rx_payload : "payloads"
    rx_payload ||--o{ rx_payload_option : "options (khi type = SELECT)"
    rx_payload_option ||--o{ rx_payload_option_bit : "bits"

    tx_command {
        uuid id PK
        integer opcode "indexed, 0-255"
        varchar name
        varchar description "nullable"
    }
    tx_payload {
        uuid id PK
        uuid tx_command_id FK "ON DELETE CASCADE"
        varchar name
        txpayloadtype type "enum SELECT hoặc INPUT"
        integer size "byte"
        integer sequence "vị trí trong frame, 1-based"
        varchar value "nullable, default cho INPUT"
        varchar description "nullable"
    }
    tx_payload_option {
        uuid id PK
        uuid payload_id FK "ON DELETE CASCADE"
        varchar name "nhãn hiển thị trên UI"
        varchar value "giá trị decimal dạng string"
    }
    rx_command {
        uuid id PK
        integer opcode "indexed, 0-255"
        varchar name
        varchar description "nullable"
    }
    rx_payload {
        uuid id PK
        uuid rx_command_id FK "ON DELETE CASCADE"
        varchar name
        varchar type "string INPUT hoặc SELECT"
        integer sequence "vị trí trong frame, 1-based"
        integer size "nullable, byte, chỉ dùng cho INPUT"
        varchar description "nullable"
    }
    rx_payload_option {
        uuid id PK
        uuid rx_payload_id FK "ON DELETE CASCADE"
        varchar name "tên nhóm sub-field"
        integer size "byte chiếm trong frame"
    }
    rx_payload_option_bit {
        uuid id PK
        uuid option_id FK "ON DELETE CASCADE"
        varchar name "tên bitfield, VD ENABLE / FAULT"
        integer start_bit "0-based, LSB-first, mỗi row đúng 1 bit"
    }
```

Bậc lồng nhau khác nhau giữa hai nhánh là có chủ đích:

- **TX sâu 3 tầng** vì UI chỉ cần render một form: mỗi payload là một input hoặc một dropdown, option là các lựa chọn của dropdown. Không có nhu cầu bẻ một byte gửi đi thành nhiều bit.
- **RX sâu 4 tầng** vì ECU đóng gói nhiều cờ trạng thái vào cùng một byte. `rx_payload_option` là đơn vị byte đọc ra khỏi frame, `rx_payload_option_bit` mô tả cách bẻ byte đó thành các trường có nghĩa để hiển thị trên console.

## 3. Nhánh TX — cấu hình lệnh gửi xuống ECU

| Bảng | Vai trò | Ghi chú cột |
|---|---|---|
| `tx_command` | Một lệnh gửi xuống ECU | `opcode` có index btree nhưng **không unique** |
| `tx_payload` | Một trường trong frame | `size` NOT NULL cho cả SELECT và INPUT — SELECT vẫn phải biết chiếm bao nhiêu byte để đóng frame |
| `tx_payload_option` | Một lựa chọn của dropdown | `value` lưu dạng string nhưng chỉ chấp nhận số decimal, xem [mục 5](#5-invariant-nằm-ở-đâu) |

`tx_payload.value` là **default hiển thị trên form**, không phải giá trị đã gửi. Giá trị thật đi kèm request `POST /api/v1/ecu/send` tại thời điểm gửi và không được ghi lại vào DB.

Tổng số byte của một TX frame payload bằng `SUM(tx_payload.size)`, ghép theo thứ tự `sequence` tăng dần, big-endian.

## 4. Nhánh RX — schema decode frame nhận về

| Bảng | Vai trò | Ghi chú cột |
|---|---|---|
| `rx_command` | Một loại frame ECU gửi lên | `opcode` index btree, **không unique** — xem bên dưới |
| `rx_payload` | Một trường trong frame | `size` nullable: NOT NULL về mặt logic với `type='INPUT'`, luôn NULL với `type='SELECT'` vì kích thước nằm ở tầng option |
| `rx_payload_option` | Một byte-group đọc ra khỏi frame | `size` NOT NULL, đơn vị byte |
| `rx_payload_option_bit` | **Một bit** trong byte-group | `start_bit` 0-based tính từ LSB; không có cột `length` vì mỗi row luôn là 1 bit |

### Vì sao `opcode` không unique

`rx_registry.find_command(opcode, data_len)` cho phép **nhiều RX command cùng opcode**, phân biệt nhau bằng tổng độ dài payload ([rx_registry.py](../../backend/app/ecu_communication/dispatcher/rx_registry.py)). Đây là yêu cầu của protocol: một số ECU dùng chung opcode cho nhiều biến thể response và chỉ khác nhau ở độ dài. Nếu đặt UNIQUE trên `opcode`, khả năng này biến mất.

Hệ quả cần biết: không có cơ chế nào ngăn tạo hai RX command **cùng opcode và cùng độ dài**. Khi đó registry lấy candidate đầu tiên tìm thấy, thứ tự không xác định.

### Expected length — cầu nối giữa schema và byte frame

`calculate_expected_length()` cộng dồn theo đúng quy tắc phân tầng ở trên:

```
expected_length = SUM(rx_payload.size WHERE type = 'INPUT')
                + SUM(rx_payload_option.size)
```

Độ dài này phải **khớp chính xác** với số byte payload nhận được. Lệch một byte, `RxDispatcher` trả `success = false` kèm cảnh báo length mismatch thay vì decode sai dữ liệu — chọn fail rõ ràng hơn là hiển thị số liệu không đáng tin.

### Thứ tự đọc bit

Mỗi row `rx_payload_option_bit` mô tả **đúng một bit**, decode bằng `(byte_value >> start_bit) & 1` trong [rx_payload_parser.py](../../backend/app/ecu_communication/dispatcher/rx_payload_parser.py) nên giá trị đọc ra luôn là 0 hoặc 1. `start_bit` đếm từ LSB; một option có `size = 1` chứa tối đa 8 bit, `start_bit >= size * 8` bị validator từ chối.

Không có khái niệm bitfield nhiều bit liền kề. Một trường rộng hơn 1 bit (ví dụ mode 2 bit) phải mô hình hoá thành các bit riêng lẻ, hoặc tách thành `rx_payload_option` riêng nếu nó chiếm trọn byte. Đây là trade-off có ý thức: mất khả năng biểu diễn trường multi-bit, đổi lại bỏ được toàn bộ logic tính capacity/overlap theo khoảng và mọi bit hiển thị trên console đều là cờ 0/1 đồng nhất.

`start_bit` không bắt buộc liên tục — backend chấp nhận map bit 0, 1, 3 và bỏ trống bit 2. Nhưng UI luôn gán `start_bit` bằng **vị trí row trong danh sách**, nên một command có khoảng trống được sửa rồi lưu lại qua UI sẽ bị dồn thành liên tục.

## 5. Invariant nằm ở đâu

DB gần như không có ràng buộc ngoài PK, FK và NOT NULL: **không có UNIQUE, không có CHECK constraint nào** trên 7 bảng này. Toàn bộ business rule sống ở tầng application. Đây là trade-off có ý thức — schema do người dùng định nghĩa động qua UI, rule thay đổi theo protocol nhanh hơn nhịp migration — nhưng nó có một hệ quả quan trọng: **ghi trực tiếp vào DB bằng SQL sẽ tạo được dữ liệu mà backend coi là không hợp lệ.** Mọi thao tác tạo/sửa command phải đi qua REST API.

| Invariant | Enforce tại | Không được enforce bởi DB |
|---|---|---|
| `opcode` trong khoảng 0–255 | Pydantic schema + validator | Cột là `integer`, nhận cả số âm và số lớn |
| `name` của payload unique trong một command | [base_cmd_validator.py](../../backend/app/validators/base_cmd_validator.py) | Không có unique index |
| `type = SELECT` phải có ≥ 1 option; `type = INPUT` không được có option | [base_cmd_validator.py](../../backend/app/validators/base_cmd_validator.py) | Không có check |
| `option.value` phải là số decimal ≤ `2^(size*8) - 1` | [tx_cmd_validator.py](../../backend/app/validators/tx_cmd_validator.py) (`_validate_single_option()`) | Cột là `varchar`, nhận chuỗi bất kỳ |
| Hai bit trong cùng option không được trùng `start_bit` | [rx_cmd_validator.py](../../backend/app/validators/rx_cmd_validator.py) (`_validate_bits()`) | Không có unique index trên `(option_id, start_bit)` |
| `sequence` liên tục từ 1 theo thứ tự client gửi | Service layer, **ghi đè** giá trị client gửi bằng `idx + 1` | Không có unique/check |

Về `sequence`: `RxPayloadCreate` có field `sequence` trong DTO nhưng service luôn ghi đè bằng vị trí trong array ([rx_command_service.py](../../backend/app/services/commands/rx_command_service.py), [tx_command_service.py](../../backend/app/services/commands/tx_command_service.py)). Thứ tự byte trong frame do **thứ tự phần tử trong JSON array** quyết định, không phải giá trị `sequence` client gửi lên.

Bất đối xứng `tx_payload.type` là PostgreSQL enum `txpayloadtype` còn `rx_payload.type` là `varchar`: TX dùng `TxPayloadType(str, Enum)` nên SQLModel sinh enum type, RX khai báo `type: str` nên thành varchar. Cùng một khái niệm, hai cách lưu. Hệ quả thực tế: thêm một payload type mới cho TX cần `ALTER TYPE` trong PostgreSQL, còn RX thì không — và RX chấp nhận ghi bất kỳ string vào cột, chỉ validator chặn.

> [!WARNING]
> TODO: Thống nhất `rx_payload.type` sang cùng enum với TX để hai nhánh có cùng mức bảo vệ ở tầng DB. Cần migration nên chưa làm.

## 6. Cascade delete

Mọi FK đều `ON DELETE CASCADE` ở cả hai tầng:
- **DB level**: `ondelete="CASCADE"` trên `Field(foreign_key=...)`.
- **ORM level**: `cascade="all, delete-orphan"` trên relationship.

Xóa một `tx_command` kéo theo toàn bộ payload và option; xóa một `rx_command` kéo theo cả 3 tầng con.

Luồng `PUT` không dựa vào cascade mà **diff tường minh theo `id`**: payload nào có `id` trong request thì update, không có `id` thì tạo mới, còn row đang tồn tại trong DB mà request không nhắc tới sẽ bị gỡ khỏi collection và xóa nhờ cascade `delete-orphan` (xem `apply_rx_update` và `sync_children` trong [command_tree_builder.py](../../backend/app/services/commands/command_tree_builder.py) và [nested_sync.py](../../backend/app/utils/nested_sync.py)). Hệ quả với client: `PUT` là **replace, không phải merge** — gửi thiếu một payload đang có nghĩa là xóa nó, và gửi payload không kèm `id` sẽ tạo row mới với UUID khác thay vì sửa row cũ.

## 7. Tạo và thay đổi schema

```mermaid
sequenceDiagram
    autonumber
    participant U as Uvicorn lifespan
    participant DB as PostgreSQL
    participant R as rx_registry (RAM)

    U->>DB: init_db() → SQLModel.metadata.create_all(engine)
    Note over DB: CREATE TABLE IF NOT EXISTS<br/>KHÔNG alter bảng đã tồn tại
    U->>DB: SELECT rx_command + 3 tầng con (selectinload)
    DB-->>U: toàn bộ RX schema
    U->>R: load_all() → map opcode → [RxCommand]
    Note over R: mọi frame RX sau đó decode<br/>từ RAM, không query DB
```

**Dự án chưa có Alembic.** `init_db()` chỉ gọi `create_all()`, nghĩa là nó tạo bảng còn thiếu và **bỏ qua hoàn toàn** bảng đã tồn tại. Thêm hoặc đổi kiểu một cột sẽ không có tác dụng gì khi restart backend; code mới sẽ chạy trên bảng cũ và lỗi ở tầng query.

Khi cần đổi cấu trúc cột, phải chạy `ALTER TABLE` thủ công. Việc xóa volume `pgdata` để `create_all()` dựng lại từ đầu sẽ **mất toàn bộ command đã cấu hình** — nếu chọn cách này, export trước bằng `GET /api/v1/sync/export` (xem [sync-api.md](../api/sync-api.md)).

`init_db()` bọc `create_all()` trong `try/except` và chỉ log warning khi thất bại, nên **backend vẫn khởi động được khi DB down**. Các route CRUD sẽ trả lỗi 500 còn phần UART/WebSocket vẫn hoạt động bình thường — có chủ đích, để mất DB không làm chết luôn đường giao tiếp với ECU.

Ba lưu ý khác về vòng đời dữ liệu:
- `rx_registry` được `sync_command()` ngay trong service khi create/update/delete, nên thay đổi RX command có hiệu lực tức thì, **không cần restart backend**.
- Ghi RX command trực tiếp vào DB bằng SQL sẽ **không** cập nhật registry, và frame nhận về vẫn bị coi là opcode chưa định nghĩa cho tới lần restart tiếp theo.
- Bảng TX không có cache tương ứng; mỗi lần gửi lệnh đều đọc DB.

## 8. Đọc dữ liệu

Mọi truy vấn lấy cấu trúc lồng nhau đều dùng `selectinload` thay vì lazy load ([base_cmd_repo.py](../../backend/app/repositories/base_cmd_repo.py), [rx_cmd_repo.py](../../backend/app/repositories/rx_cmd_repo.py), [tx_cmd_repo.py](../../backend/app/repositories/tx_cmd_repo.py)). Lý do: `RxDispatcher` chạy trên thread riêng và đọc object từ registry sau khi Session đã đóng — object lazy-load sẽ ném `DetachedInstanceError` giữa luồng decode frame. Eager load một lần lúc startup loại bỏ hẳn lớp lỗi này.

Endpoint list (`GET /tx-commands/`, `GET /rx-commands/`) trả về bản rút gọn không kèm payload, phân trang bằng `offset`/`limit` mặc định 100. Chỉ endpoint detail theo `id` mới trả full nested structure.
