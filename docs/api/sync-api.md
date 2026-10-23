# Sync API Documentation

## Tổng quan (Overview)

Sync API cung cấp khả năng Export và Import toàn bộ cấu hình các tập lệnh giao tiếp ECU (`TxCommand` và `RxCommand`) cùng toàn bộ các dữ liệu phân cấp (payloads, options, bits) dưới định dạng file `.zip`.

Tính năng này giúp dễ dàng sao lưu, chia sẻ cấu hình giữa các môi trường khác nhau, hoặc đồng bộ hóa tập lệnh cho ECU.

Tất cả các định danh (ID) trong hệ thống đã được thiết kế sử dụng `UUID` để đảm bảo tính duy nhất và tránh xung đột khi import dữ liệu từ các nguồn khác nhau.

## Endpoints

### 1. Export Data (`GET /api/v1/sync/export`)

Xuất cấu hình thành một file nén `.zip`.

- **URL:** `/api/v1/sync/export`
- **Method:** `GET`
- **Query Parameters:**
  - `tx_ids` (optional, lặp lại được): UUID của `TxCommand`, ví dụ `?tx_ids=<uuid1>&tx_ids=<uuid2>`. Chỉ export các `TxCommand` được liệt kê; nếu bỏ trống thì không export `TxCommand` nào.
  - `rx_ids` (optional, lặp lại được): UUID của `RxCommand`, cùng cách dùng như `tx_ids`.
- **Response:**
  - `200 OK`: Trả về một file `.zip` (Content-Type: `application/zip`) chứa cấu trúc dữ liệu xuất.
  - `400 Bad Request`: Khi cả `tx_ids` và `rx_ids` đều rỗng (yêu cầu ít nhất một ID để export).
  - `404 Not Found`: Khi bất kỳ UUID nào trong `tx_ids` hoặc `rx_ids` không tồn tại trong database.
  - `422 Unprocessable Entity`: Khi UUID truyền vào sai định dạng.
  - `500 Internal Server Error`: Nếu có lỗi trong quá trình tạo file zip.

#### Cấu trúc file ZIP trả về:
```
package.zip
├── metadata.json
├── tx-command-data/
│   ├── <tx_uuid_1>.json
│   ├── <tx_uuid_2>.json
├── rx-command-data/
│   ├── <rx_uuid_1>.json
│   └── <rx_uuid_2>.json
```

- **`metadata.json`**: Chứa thông tin về gói dữ liệu, bao gồm phiên bản, ngày xuất, và danh sách các file (manifest).
- **`tx-command-data/*.json`**: Chứa chi tiết mỗi `TxCommand` (bao gồm đầy đủ payload).
- **`rx-command-data/*.json`**: Chứa chi tiết mỗi `RxCommand` (bao gồm đầy đủ payload).

### 2. Import Data (`POST /api/v1/sync/import`)

Nhập cấu hình từ một file `.zip` (được tạo ra bởi API export).

- **URL:** `/api/v1/sync/import`
- **Method:** `POST`
- **Content-Type:** `multipart/form-data`
- **Form Data Parameters:**
  - `file`: File `.zip` chứa dữ liệu cấu hình.
- **Response:**
  - `200 OK`: Import thành công, body `{ "success": true, "message": "Import successful." }`.
  - `400 Bad Request`: Không phải file `.zip` hoặc sai content-type, ZIP hỏng, thiếu `metadata.json`, sai `package_type`, thiếu hoặc sai UUID `id` của command, schema command không hợp lệ, hoặc dung lượng giải nén vượt giới hạn (chống zip bomb).
  - `413 Payload Too Large`: File tải lên vượt `MAX_UPLOAD_BYTES`.
  - `409 Conflict`: Khi UUID của command trong file zip đã tồn tại sẵn trong database.

#### Quy trình xử lý Import:
1. Đọc và parse file `.zip` in-memory.
2. Kiểm tra tính hợp lệ của `metadata.json` và manifest.
3. Validate toàn bộ các file `.json` dựa trên schema Pydantic (`TxCommandCreateWithPayloads` và `RxCommandCreate`).
4. Kiểm tra xung đột ID (nếu một `UUID` đã tồn tại trong DB, hệ thống sẽ từ chối import và trả về mã lỗi `409` để ngăn chặn thay đổi dữ liệu không lường trước).
5. Sau khi pass tất cả validation, thực hiện lưu trữ vào database. Bất kỳ lỗi nào xảy ra trong quá trình ghi DB sẽ tự động rollback.

## UUID System

Hệ thống lưu trữ ID sử dụng `UUID` (Universally Unique Identifier) thay thế cho Integer tự tăng truyền thống nhằm:
- Bảo toàn tính vẹn toàn (integrity) giữa các bảng quan hệ cha-con khi export và import.
- Không lo bị xung đột khóa chính (Primary Key conflict) khi merge dữ liệu từ nhiều nguồn khác nhau.
- Bất kỳ client nào gọi API tạo record cũng có thể biết trước ID nếu tự generate UUID (tương lai).
