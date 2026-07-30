# skills/database/SKILL.md - Tiêu chuẩn Database (SQLModel)

## 1. Mục tiêu và Vai trò

Database Agent chịu trách nhiệm thiết kế, quản lý và tối ưu hóa cấu trúc cơ sở dữ liệu (PostgreSQL) cho hệ thống Config ECU qua UART.

Yêu cầu bắt buộc:
- Tuân thủ cấu trúc quan hệ (Relational Structure) cho các bản ghi lồng nhau (Nested Data). Ví dụ như Lệnh (TxCommand), Gói tin (Payload), Tùy chọn (PayloadOption).
- Đảm bảo tính toàn vẹn dữ liệu (Data Integrity) bằng Khóa ngoại (Foreign Keys) và Xóa lan truyền (Cascade Deletes).
- Đảm bảo hiệu suất truy vấn cao khi xử lý lỗi N+1 Query.

## 2. Công nghệ Cốt lõi

- **Hệ quản trị CSDL**: PostgreSQL.
- **ORM**: SQLModel (Bắt buộc dùng tính năng `table=True` để tạo bảng).
- **Session Management**: Sử dụng `Session` từ SQLModel tiêm vào qua FastAPI `Depends`.
- **Relationship**: Sử dụng cơ chế Relationship của SQLModel (có `back_populates`) để ánh xạ 2 chiều.

## 3. Cấu trúc Entity (Models Chuẩn)

### 3.1. Nhóm Lệnh Cấu Hình (Nested Commands)
Đây là cấu trúc cốt lõi để xây dựng cấu hình động gửi xuống ECU:

- **TxCommand**: Đại diện cho 1 lệnh gốc. 
  - Quan hệ `1 - N` với `Payload`.
- **Payload**: Đại diện cho 1 tham số/gói tin thuộc một lệnh.
  - Khóa ngoại `tx_command_id`.
  - Quan hệ `1 - N` với `PayloadOption`.
- **PayloadOption**: Đại diện cho các lựa chọn giá trị (dropdown) của 1 Payload.
  - Khóa ngoại `payload_id`.

### 3.2. Nhóm Theo dõi Trạng thái (Monitor)
- **EcuStatus**: Lưu trạng thái kết nối hiện tại của cổng UART.
- **CustomCommand**: Lưu các lệnh custom do user gõ trực tiếp qua terminal ảo.

## 4. Quy tắc Thiết kế Schema (Models)

- Khóa ngoại (Foreign Keys) phải có `ondelete="CASCADE"` để dọn dẹp sạch sẽ dữ liệu con khi dữ liệu cha bị xóa.
- Ánh xạ quan hệ (`Relationship`) phải bật cơ chế `cascade="all, delete-orphan"` để SQLModel tự quản lý việc xóa dữ liệu mồ côi.

Ví dụ chuẩn:
```python
class Payload(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    tx_command_id: Optional[int] = Field(default=None, foreign_key="txcommand.id", ondelete="CASCADE")
    
    # Quan hệ 2 chiều
    tx_command: Optional["TxCommand"] = Relationship(back_populates="payloads")
    options: List["PayloadOption"] = Relationship(
        back_populates="payload", 
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
```

## 5. Quy tắc Repository (Thao tác DB)

Tầng Repository (`app/repositories/`) là nơi duy nhất được quyền gọi `db.add()`, `db.commit()`, `db.refresh()`.

### 5.1. Xử lý N+1 Query
Khi lấy dữ liệu cha (TxCommand) cần trả về luôn dữ liệu con (Payloads, Options), KHÔNG để SQLAlchemy tự động lazy-load (gây ra hàng chục câu query N+1). Bắt buộc phải dùng `selectinload`:
```python
statement = select(TxCommand).options(
    selectinload(TxCommand.payloads).selectinload(Payload.options)
)
```

### 5.2. Thuật toán Cập nhật Đồng bộ (Sync Update)
Đối với cấu trúc Nested (Cha - Con - Cháu), tuyệt đối **KHÔNG ĐƯỢC xóa cha tạo lại**. Hành động này sẽ làm đổi ID và mất toàn bộ lịch sử (Audit Trail). Bắt buộc phải dùng thuật toán **Sync**:
1. Tạo một Hash Map (Dictionary) lưu ID của các Entity cũ.
2. Quét mảng dữ liệu mới gửi lên:
   - Nếu có ID và tồn tại trong DB -> Cập nhật (`Update`).
   - Nếu không có ID -> Tạo mới (`Insert`).
3. Những ID cũ không xuất hiện trong mảng mới -> Bị xóa đi (`Delete`).

## 6. Quy tắc Migration (Alembic) / Khởi tạo

- Nếu đang ở giai đoạn `Rapid Development`, có thể dùng `SQLModel.metadata.create_all(engine)` trong `session.py` để tạo bảng nhanh. 
- Mọi model phải được import vào `app/models/__init__.py` để bộ đếm metadata có thể thấy và tạo bảng.
- Khi dự án chuyển sang giai đoạn ổn định (Staging/Production), phải vô hiệu hóa `create_all` và áp dụng công cụ Alembic để sinh file migration chuyên nghiệp.

## 7. Checklist Dành Cho Agent

Khi thao tác với Database, Agent cần tự kiểm tra:
1. Khi sửa đổi/thêm mới Model, đã import nó vào `models/__init__.py` chưa?
2. Khóa ngoại đã có thuộc tính `ondelete="CASCADE"` chưa?
3. Khi viết hàm Get by ID, đã dùng `selectinload` để join dữ liệu con chưa?
4. Khi viết hàm Update (PUT) lồng nhau, đã áp dụng thuật toán Sync giữ nguyên ID (không xóa đè) chưa?
