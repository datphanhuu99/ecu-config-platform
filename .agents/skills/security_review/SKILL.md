# skills/security_review/SKILL.md - Security Review Agent Skills

## 1. Mục đích

Định nghĩa các quy tắc bảo mật và tiêu chí đánh giá cho thiết kế và vận
hành ứng dụng.

## 2. Phạm vi

- Xác thực và phân quyền
- Xác thực, kiểm tra và làm sạch dữ liệu đầu vào
- Quản lý bí mật và thông tin xác thực
- Kiểm soát truy cập và CORS
- Xử lý lỗi và ghi log
- Bảo vệ dữ liệu và khả năng kiểm toán

## 3. Quy tắc

- Không bao giờ tin tưởng dữ liệu từ client; phải xác thực và làm sạch tất cả dữ liệu bên ngoài
- Bắt buộc xác thực và phân quyền tại mọi ranh giới được bảo vệ
- Chỉ lưu trữ bí mật trong biến môi trường hoặc kho bảo mật
- Giới hạn CORS theo đúng origin, method và header cần thiết
- Không để lộ chi tiết triển khai nội bộ hoặc stack trace trong response
- Ghi log các sự kiện liên quan đến bảo mật nhưng không bao gồm dữ liệu nhạy cảm
- Kiểm tra quyền trước khi trả về dữ liệu hoặc tạo URL
- Áp dụng nguyên tắc đặc quyền tối thiểu cho service, credential và quyền truy cập storage

## 4. Xác thực và Phân quyền

- Sử dụng mô hình xác thực nhất quán dựa trên token hoặc session
- Kiểm tra thời hạn, chữ ký và claims của token
- Tách biệt logic xác thực khỏi logic phân quyền
- Trả về `401 Unauthorized` cho request chưa xác thực và
    `403 Forbidden` cho request không có quyền truy cập

## 5. Xác thực Dữ liệu Đầu vào

- Xác thực toàn bộ request payload, path params và query params
- Từ chối các field không xác định và giá trị không được hỗ trợ
- Sử dụng schema và danh sách tham số được cho phép
- Chuẩn hóa dữ liệu đầu vào trước khi xử lý

## 6. Quản lý Bí mật

- Không commit credential, API key hoặc token vào source control
- Sử dụng biến môi trường hoặc công cụ quản lý bí mật an toàn
- Tránh ghi log bí mật hoặc giá trị cấu hình nhạy cảm
- Xoay vòng credential định kỳ

## 7. Lỗi và Ghi log

- Trả về thông báo lỗi chung cho các lỗi nhạy cảm về bảo mật
- Sử dụng cấu trúc error payload cho client nhưng không bao gồm chi tiết nội bộ
- Ghi log lỗi đầy đủ ở phía nội bộ để phục vụ debug
- Không để lộ database query, stack trace hoặc dữ liệu debug cho người dùng

## 8. Khả năng Kiểm toán

- Ghi log các lần xác thực thất bại, bị từ chối quyền và hoạt động đáng ngờ
- Bao gồm request ID và metadata ngữ cảnh trong log
- Theo dõi các lỗi lặp lại hoặc các mẫu truy cập bất thường

## 9. Checklist

- Dữ liệu đầu vào được xác thực và làm sạch ở phía server
- Xác thực và phân quyền được thực thi
- Bí mật không được đưa vào source control
- CORS được giới hạn theo các origin cần thiết
- Response lỗi không tiết lộ thông tin nội bộ
- Log bảo mật không chứa dữ liệu nhạy cảm
- Quyền được kiểm tra trước khi trả về tài nguyên
- Nguyên tắc đặc quyền tối thiểu được áp dụng nhất quán