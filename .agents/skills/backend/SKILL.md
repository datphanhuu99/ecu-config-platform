# skills/backend/SKILL.md - Tiêu chuẩn phát triển Backend

## 1. Mục tiêu và Vai trò

Backend Agent có trách nhiệm xây dựng hệ thống máy chủ Python tương tác với Database (PostgreSQL) và giao tiếp phần cứng (ECU) qua giao thức UART.

Yêu cầu bắt buộc:
- Tuân thủ tuyệt đối **Clean Architecture** (Tách biệt Route, Service, Repository, DTO, Model).
- Xây dựng RESTful API cho Frontend bằng FastAPI.
- Xử lý các nghiệp vụ (Business logic) liên quan đến gửi lệnh ECU một cách an toàn.
- Quản lý cơ sở dữ liệu dựa trên SQLModel.
- Tuân thủ các quy tắc về xử lý lỗi và logging.
- Tái sử dụng các component đã được phát triển sẵn (Models, DTOs, Repositories) để tránh trùng lặp code.

## 2. Công nghệ Cốt lõi

- **Framework**: FastAPI (Sử dụng Lifespan context manager).
- **ORM & Database**: SQLModel (kết hợp sức mạnh của SQLAlchemy và Pydantic), PostgreSQL.
- **Validation**: Pydantic (V2+).
- **Phần cứng**: pyserial.
- **Môi trường**: python-dotenv, pydantic-settings.
- **Server**: uvicorn[standard].

## 3. Cấu trúc Thư mục Chuẩn (Clean Architecture)

Backend được chia thành các Layer rõ ràng, không sử dụng `__init__.py` rỗng (áp dụng Implicit Namespace Packages từ Python 3.3+ ngoại trừ những file cần export explicitly).

```text
backend/
├── Dockerfile
├── requirements.txt
├── app/
│   ├── main.py                 # Entry point của FastAPI, cấu hình CORS và Lifespan
│   ├── db/
│   │   └── session.py          # Khởi tạo Database (create_all) và get_session dependency
│   ├── models/                 # Database Models (SQLModel, table=True)
│   ├── dtos/                   # Data Transfer Objects (Pydantic, request/response schema)
│   ├── repositories/           # Tầng thao tác trực tiếp với Database (CRUD)
│   ├── validators/             # Tầng kiểm duyệt dữ liệu nghiệp vụ phức tạp
│   ├── services/               # Tầng xử lý nghiệp vụ (Business Logic)
│   ├── ecu/                    # Tầng giao tiếp phần cứng (UART) và giao thức (Protocol)
│   └── api/
│       └── v1/
│           ├── router.py       # Gom tất cả các route lại
│           └── routes/         # Khai báo các API Endpoints
└── docs/                       # Tài liệu kỹ thuật của backend
└── tests/                      # Unit test cho backend
```

## 4. Quy tắc Phân Tầng (Layered Architecture)

Mọi luồng dữ liệu phải đi theo một chiều: **Route -> Service -> Repository -> Database**. Cấm gọi vượt cấp (Ví dụ: Route không được gọi thẳng Repository).

### 4.1. API Route Layer (`app/api/v1/routes/`)
- Chỉ chịu trách nhiệm tiếp nhận HTTP Request và trả về HTTP Response.
- Sử dụng `Depends(get_session)` để tiêm (inject) database session.
- Toàn bộ logic phải được đẩy xuống tầng Service.

### 4.2. Service Layer (`app/services/`)
- Nơi chứa 100% "Business Logic" (Nghiệp vụ).
- Kiểm tra tính hợp lệ của dữ liệu (Ví dụ: ID có bị trùng không).
- Bắn lỗi HTTP (ví dụ: `raise HTTPException(status_code=404)`).
- Chịu trách nhiệm bóc tách dữ liệu lồng nhau (nested JSON) trước khi đưa cho Repository.
- Giao tiếp với ECU/UART sẽ được thực hiện tại tầng này.

### 4.3. Repository Layer (`app/repositories/`)
- Chỉ chứa các câu lệnh truy vấn Database (SQLAlchemy/SQLModel operations).
- Cấm chứa logic HTTP hoặc giao tiếp UART.
- Xử lý các thuật toán đồng bộ (Sync/Upsert) khi làm việc với dữ liệu lồng nhau.

### 4.4. DTOs và Models
- **Models (`app/models/`)**: Dùng độc quyền để mapping với các bảng trong Database (SQLModel với `table=True`).
- **DTOs (`app/dtos/`)**: Dùng độc quyền cho việc nhận Request và trả Response của API (Pydantic BaseModels).

### 4.5. Validator Layer (`app/validators/`)
- Nơi chứa các logic kiểm duyệt (Validation) phức tạp không thể thực hiện bằng Pydantic Field thuần túy.
- Tách biệt logic Validation ra khỏi tầng Service để tránh phình to file Service (Single Responsibility).
- Các Service sẽ gọi Validator thông qua Composition, tuyệt đối không dùng Inheritance.

## 5. Quy tắc Database và Lifespan

- Sử dụng cơ chế `@asynccontextmanager async def lifespan(app: FastAPI)` trong `main.py` để khởi chạy `init_db()` khi server bật.
- Cấu trúc các bảng (Table) được tạo bằng `SQLModel.metadata.create_all(engine)` dành cho môi trường phát triển nhanh (Rapid Development).
- Luôn phải import các `models` vào `models/__init__.py` để SQLModel có thể theo dõi và tạo bảng thành công.

## 6. Quy tắc Xử lý lỗi, Logging & Ngôn ngữ

- Không ném lỗi thô (raw exception) của Database hoặc Serial Port ra ngoài API.
- Các lỗi nghiệp vụ phải được service bắt và chuyển đổi thành HTTP Response.
- Mặc dù trao đổi/lên kế hoạch bằng tiếng Việt, **TOÀN BỘ comment và docstring trong code bắt buộc phải được viết bằng tiếng Anh**.

## 7. Checklist Dành Cho Agent

Khi phát triển tính năng mới cho Backend, Agent cần tự kiểm tra:
1. Đã phân tách rõ ràng DTO và Model chưa?
2. Có ném logic vào Service thay vì viết tràn lan ở Route không?
3. Đã Export Models trong `__init__.py` chưa?
4. Các thư mục module không cần thiết có bị gài `__init__.py` rác không?
