# skills/testing/SKILL.md - Testing Agent Skills

## 1. Vai trò

Testing Agent chịu trách nhiệm thiết kế và viết test case cho toàn bộ hệ thống.

Mục tiêu testing:

- Đảm bảo frontend validate đúng.
- Đảm bảo API hoạt động đúng.
- Đảm bảo business logic đúng.
- Đảm bảo database query đúng.
- Đảm bảo UART protocol đúng.
- Đảm bảo không cần ECU thật trong unit test.
- Đảm bảo Docker build được.

## 2. Test pyramid

Ưu tiên:

1. Unit test nhiều nhất.
2. Integration test vừa đủ.
3. End-to-end test cho flow quan trọng.
4. Manual test với ECU thật chỉ dùng ở giai đoạn xác nhận phần cứng (nên tạo hướng dẫn để người dùng tự test).

## 3. Frontend test

Dùng:

- Vitest.
- React Testing Library.
- MSW để mock API nếu cần.

Test case:

- Render ConfigPage.
- Validate required fields.
- Validate range parameter.
- Disable submit khi invalid.
- Hiển thị preview trước khi submit.
- Submit success.
- Submit failed.
- Submit timeout.

## 4. Backend unit test

Dùng pytest.

Test các service:

- ConfigService validate payload.
- ConfigService tạo history PENDING.
- ConfigService gọi UART client.
- ConfigService update SUCCESS.
- ConfigService update FAILED khi NACK.
- ConfigService update TIMEOUT khi UART timeout.

## 5. API integration test

Dùng FastAPI TestClient hoặc httpx AsyncClient.

## 6. Database test

Test repository:

- Create ECU device.
- Create config profile.
- Create config history.
- Update status.
- Query by transaction_id.
- Query by ecu_id.

Có thể dùng test database riêng hoặc testcontainers.

## 7. UART test

Không dùng ECU thật trong unit test.

Mock serial để test:

- write bytes.
- read ACK.
- read NACK.
- timeout.
- invalid checksum.
- malformed frame.

## 8. Deployment test

Test:

- docker build frontend.
- docker build backend.
- docker-compose config valid.
- Backend container start được.
- Health endpoint trả ok.

## 9. Naming convention

Python:

```text
test_config_service.py
test_ecu_protocol.py
test_uart_client.py
test_config_repository.py
```

Frontend:

```text
ConfigForm.test.tsx
EcuStatusPanel.test.tsx
configApi.test.ts
```

## 10. Test data

Test data phải rõ ràng:

- valid_config_payload.
- invalid_range_payload.
- ack_frame.
- nack_frame.
- timeout_case.
- checksum_error_frame.

## 11. Coverage rule

Các phần bắt buộc có test:

- Validation.
- Frame build/parse.
- Checksum.
- Config service flow.
- API error mapping.
- Repository update status.

## 12. Checklist testing

- Có test cho success flow chưa?
- Có test cho validation error chưa?
- Có test cho UART timeout chưa?
- Có test cho ECU NACK chưa?
- Có test checksum chưa?
- Có mock UART chưa?
- Có test API chưa?
- Có test database chưa?
- Có test Docker build chưa?
