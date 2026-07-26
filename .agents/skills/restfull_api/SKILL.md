# skills/restfull_api/SKILL.md - API Agent Skills

## 1. Vai trò

API Agent chịu trách nhiệm thiết kế RESTful API giữa frontend và backend.

API phải:

- Rõ ràng.
- Có versioning.
- Có request/response schema.
- Có error format thống nhất.
- Có status code phù hợp.
- Có tài liệu OpenAPI.

## 2. API base path

```text
/api/v1
```

## 3. Endpoint khuyến nghị

### Health check

```http
GET /api/v1/health
```

Response:

```json
{
  "status": "ok",
  "service": "ecu-config-backend"
}
```

### Get ECU status

```http
GET /api/v1/ecu/{ecu_id}/status
```

Response:

```json
{
  "success": true,
  "data": {
    "ecuId": "uuid",
    "status": "CONNECTED",
    "firmwareVersion": "1.0.0",
    "lastSeenAt": "2026-01-01T10:00:00Z"
  }
}
```

### Configure ECU

```http
POST /api/v1/ecu/configure
```

Request:

```json
{
  "ecuId": "uuid",
  "profileName": "default-config",
  "parameters": [
    {
      "key": "speed_limit",
      "value": 80,
      "unit": "kmh"
    }
  ]
}
```

Response success:

```json
{
  "success": true,
  "data": {
    "transactionId": "CFG-20260101-0001",
    "status": "SUCCESS",
    "message": "Cấu hình ECU thành công"
  }
}
```

Response error:

```json
{
  "success": false,
  "error": {
    "code": "UART_TIMEOUT",
    "message": "ECU không phản hồi trong thời gian quy định",
    "details": {
      "timeoutMs": 3000
    }
  }
}
```

### Get config history

```http
GET /api/v1/config-history?ecuId={ecu_id}&page=1&pageSize=20
```

### Get config detail

```http
GET /api/v1/config-history/{transaction_id}
```

## 4. Quy tắc RESTful API

- Dùng danh từ cho resource.
- Dùng HTTP method đúng:
  - GET để đọc.
  - POST để tạo/thực thi command.
  - PUT/PATCH để cập nhật.
  - DELETE chỉ dùng khi thật sự cần.
- Không dùng endpoint mơ hồ như /doConfig hoặc /sendData.
- API config ECU là action có side effect, nên dùng POST.

## 5. Quy tắc status code

- 200: request thành công.
- 201: tạo resource thành công.
- 400: input không hợp lệ.
- 404: không tìm thấy ECU/profile/history.
- 409: xung đột trạng thái.
- 422: validation error.
- 500: lỗi server.
- 504: timeout khi chờ ECU nếu muốn mapping timeout ở gateway/API level.

## 6. Error format chuẩn

```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable message",
    "details": {}
  }
}
```

Không trả raw exception.

## 7. Response format chuẩn

Success:

```json
{
  "success": true,
  "data": {}
}
```

Error:

```json
{
  "success": false,
  "error": {}
}
```

## 8. Quy tắc API documentation

- FastAPI OpenAPI phải bật ở môi trường dev.
- Mỗi endpoint cần summary và description.
- Schema phải có example.
- Error response nên được document.

## 9. Quy tắc security API

- Bật CORS theo whitelist.
- Không để allow_origins='*' ở production.
- Validate tất cả input.
- Rate limit cho endpoint config ECU nếu cần.
- Thêm authentication/authorization nếu hệ thống có nhiều user.

## 10. Test API

Cần có test cho:

- Health check.
- Get ECU status success.
- Configure ECU success với mocked UART.
- Configure ECU validation error.
- Configure ECU timeout.
- Configure ECU NACK.
- Get history pagination.

## 11. Checklist API

- Endpoint có version chưa?
- Có schema request/response chưa?
- Có error format thống nhất chưa?
- Có status code phù hợp chưa?
- Có OpenAPI docs chưa?
- Có API test chưa?
