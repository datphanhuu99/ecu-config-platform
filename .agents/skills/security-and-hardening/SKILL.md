---
name: security-and-hardening
description: Review và gia cố security tại các boundary của frontend, backend, database, ECU, AI provider và deployment.
---

# Security và Hardening

## Boundary model

Kiểm tra dữ liệu đi giữa user → frontend → backend → database/ECU/provider. Ở mỗi boundary: validate, authorize, normalize, limit và audit phù hợp.

## Kiểm tra chính

- Authentication, authorization và object ownership.
- SQL injection, command injection, XSS, SSRF, path traversal.
- CORS, CSRF, rate limit, timeout, retry và payload size.
- Secret trong code, log, response, `.env`, CI và git history.
- External data và model output được xem là untrusted.
- Dependency source, license, vulnerability và lockfile.

## Agent safety

- Không tự chạy destructive command.
- Không thay đổi permission, firewall, production secret hoặc privileged container khi chưa được xác nhận.
- Tool/function calling phải có schema, permission tối thiểu và backend validation.

## Severity

Credential leak, remote code execution, auth bypass, injection hoặc data loss là Critical và phải block merge. Finding khác cần nêu impact, likelihood, evidence và remediation.

## Verification

Test negative cases, kiểm tra log/response đã redact, review dependency diff và xác nhận security control hoạt động ở boundary thực tế.

## Threat-model workflow

1. Liệt kê asset, actor, trust boundary, entry point và data flow.
2. Phân loại input: user, file, database, ECU, API, log và environment đều là untrusted khi đi qua boundary.
3. Kiểm tra authentication, authorization, validation, encoding, rate limit, secret handling và auditability.
4. Đánh giá abuse case: injection, SSRF, path traversal, replay, privilege escalation, denial of service và data exfiltration.
5. Chọn mitigation tại boundary phù hợp; defense-in-depth không thay thế control bắt buộc.

## Không được làm

- Không commit secret, token, private key hoặc dump dữ liệu thật.
- Không disable TLS, auth, CSRF/CORS control hoặc certificate verification để “debug nhanh”.
- Không đưa stack trace, SQL, path nội bộ hoặc credential vào response/log.
- Không chạy security test destructive trên production.

Severity phải gắn với impact, likelihood, evidence và remediation owner; Critical gồm auth bypass, injection, RCE, credential exposure và data loss.
