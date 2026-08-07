# Cấu trúc Database (Database Schema)

Database của hệ thống sử dụng **PostgreSQL** kết hợp ORM là **SQLModel**. Trọng tâm của Database là quản lý các Lệnh truyền xuống ECU (TxCommand) với cấu trúc dữ liệu lồng nhau phức tạp.

## 1. Sơ đồ Quan hệ (ERD)

```mermaid
erDiagram
    TxCommand ||--o{ Payload : contains
    Payload ||--o{ PayloadOption : has
    
    TxCommand {
        int id PK "Ví dụ: 0x01, 0x02"
        string name
        string description
    }
    Payload {
        int id PK
        string name
        int sequence "Thứ tự sắp xếp byte"
        int size "Kích thước byte"
        string type "SELECT hoặc INPUT"
        string value "Giá trị mặc định"
        int tx_command_id FK
    }
    PayloadOption {
        int id PK
        string name "Tên hiển thị UI"
        string value "Giá trị thực (số)"
        int payload_id FK
    }
```

## 2. Cơ chế Xóa Lan Truyền (Cascade Delete)
Cả `TxCommand` và `Payload` đều được cấu hình `cascade="all, delete-orphan"`. Điều này có nghĩa là:
- Khi xóa 1 `TxCommand`, toàn bộ các `Payload` và `PayloadOption` trực thuộc lệnh đó sẽ tự động bị xóa khỏi DB.
- Khi cập nhật cấu trúc lệnh và bỏ đi một `Payload` (không truyền ID), hệ thống sẽ tự động dọn dẹp nó trong DB.

## 3. Quản trị Rủi ro (Pitfalls)

### Lỗi Lazy Loading sau khi đóng Session
- **Vấn đề**: Khi Route trả về một `TxCommand` object có chứa `payloads`, nếu Session DB đã đóng, SQLModel (SQLAlchemy) sẽ ném lỗi bới vì nó cố gắng Query thêm dữ liệu (Lazy Load) khi cần parse sang JSON.
- **Cách khắc phục**: Ở tầng Repository (`tx_command_repo.py`), chúng ta sử dụng `selectinload()` trong kỹ thuật Eager Loading:
```python
statement = (
    select(TxCommand)
    .where(TxCommand.id == command_id)
    .options(
        selectinload(TxCommand.payloads).selectinload(Payload.options)
    )
)
```
Kỹ thuật này đảm bảo mọi dữ liệu lồng nhau đều được nạp sẵn vào bộ nhớ (RAM) bằng 1 câu truy vấn bổ sung duy nhất, bất chấp Session đã đóng hay chưa.
