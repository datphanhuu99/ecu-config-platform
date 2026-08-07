# Kiến trúc Tổng quan (Clean Architecture)

Backend của hệ thống Cấu hình ECU được xây dựng dựa trên nguyên tắc **Clean Architecture** kết hợp với framework **FastAPI**. Mục tiêu cốt lõi là tách biệt hoàn toàn phần giao tiếp HTTP (Routes) khỏi phần xử lý nghiệp vụ (Services) và phần tương tác Database (Repositories).

## 1. Cấu trúc Các Tầng (Layers)

Luồng dữ liệu (Data Flow) trong ứng dụng được bắt buộc đi theo một chiều duy nhất:
`Client (HTTP) -> Routes -> Services -> Repositories -> Database`

### 1.1. API Routes (`app/api/v1/routes/`)
- **Nhiệm vụ**: Chỉ làm nhiệm vụ tiếp nhận HTTP Request, gọi Service tương ứng, và trả về HTTP Response.
- **Quy tắc**: Tuyệt đối không chứa logic nghiệp vụ, không trực tiếp thao tác Database. Mọi tham số cần thiết được validate cơ bản qua Pydantic (DTOs).

### 1.2. Services (`app/services/`)
- **Nhiệm vụ**: Chứa 100% Business Logic của hệ thống.
- **Quy tắc**: 
  - Đóng vai trò cầu nối giữa Route và Repository. 
  - Đảm nhận việc xử lý logic phức tạp (ví dụ: bóc tách nested JSON).
  - Sử dụng Composition để gọi các Validator chuyên biệt kiểm tra dữ liệu.
  - Tự động ném ra `HTTPException` nếu dữ liệu vi phạm nghiệp vụ.

### 1.3. Validators (`app/validators/`)
- **Nhiệm vụ**: Tách biệt logic kiểm tra tính hợp lệ của dữ liệu (Validation) khỏi tầng Service để tránh phình to code.
- **Quy tắc**: Xử lý các logic mà Pydantic Field không thể bao quát (Ví dụ: Kiểm tra duplicate name trong list, đối chiếu giá trị gửi xuống với cấu hình trong DB).

### 1.4. Repositories (`app/repositories/`)
- **Nhiệm vụ**: Độc quyền tương tác với Cơ sở dữ liệu (PostgreSQL) thông qua SQLModel.
- **Quy tắc**: Chứa thuần túy các thao tác CRUD. Trả kết quả về cho Service xử lý tiếp. Tuyệt đối không chứa lỗi HTTP (400, 404, 500) ở tầng này.

### 1.5. DTOs và Models
- **DTOs (`app/dtos/`)**: Các class Pydantic (`BaseModel`) dùng làm Schema cho Request và Response của API. Đóng vai trò hợp thức hóa dữ liệu ở vòng ngoài (bắt lỗi kiểu dữ liệu).
- **Models (`app/models/`)**: Các class SQLModel (`table=True`) dùng để ánh xạ trực tiếp thành các bảng trong PostgreSQL.

## 2. Quản lý Vòng đời (Lifespan)

Hệ thống sử dụng cơ chế `@asynccontextmanager async def lifespan(app: FastAPI)` tại `main.py`.
- Khi khởi động server (`startup`): Gọi `init_db()` để tạo các bảng (nếu chưa có) tự động thông qua `SQLModel.metadata.create_all`.
- Cơ chế này an toàn và hiện đại hơn so với các event handler cũ của FastAPI.
