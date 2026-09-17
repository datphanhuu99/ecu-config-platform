---
name: deployment
description: Nguyên tắc chung để đóng gói, cấu hình môi trường và triển khai hệ thống cấu hình ECU qua Docker/Docker Compose — image, secret, volume, network, health check, migration, rollback.
---

# Deployment

Skill này chỉ nói về deployment: cách một artifact chạy được ổn định trên môi trường mục tiêu.

Nguyên tắc chung, không kê tên file hay service cụ thể của dự án. Khi áp dụng, chọn tên và cấu trúc phù hợp với hệ thống hiện có.

## 1. Ranh giới môi trường

Xác định rõ ba ranh giới tách bạch:

- Local dev — chạy trên máy lập trình viên. Ưu tiên iteration nhanh, dữ liệu giả, phần cứng có thể giả lập ở tầng cổng.
- Staging — bản sao production về mặt cấu hình, dữ liệu và phần cứng giới hạn. Là nơi verify release trước khi lên production.
- Production — môi trường thật, có phần cứng ECU thật, có dữ liệu người dùng thật.

Quy tắc:

- Cùng một image chạy được ở cả ba môi trường. Khác biệt chỉ nằm ở cấu hình runtime (env vars, mount, secret), không nằm trong image.
- Không "build khác" cho staging và production. Không có cờ `if env == 'production'` trong code để đổi behavior.
- Local có thể lỏng hơn về secret; staging/production tuyệt đối không dùng secret mặc định.

## 2. Container image

- Dùng multi-stage build để tách builder (compile, cài dev dependency) khỏi runtime (chỉ artifact + runtime lib). Image runtime phải nhỏ và không mang toolchain.
- Base image chọn bản slim/alpine có tag rõ ràng (ví dụ `python:3.11-slim`, `node:18-alpine`). Không dùng tag `latest` — không reproducible, âm thầm nhảy version giữa hai lần build.
- Pin version của base image và dependency; đổi version là một PR riêng, không lẫn với feature.
- .dockerignore phải loại: `node_modules/`, `__pycache__/`, `.venv/`, thư mục test lớn, credential file, log, artifact build local. Không có `.dockerignore` = image phình + rò rỉ file nhạy cảm.
- Không copy `node_modules` hoặc `.venv` từ máy local vào image — luôn cài lại từ lockfile bên trong builder stage.
- Đặt `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1` cho Python để log ra stdout ngay và không sinh `.pyc` trong container.
- Trong image runtime, chạy dịch vụ bằng non-root user ở production. Chỉ dùng root trong builder hoặc khi buộc phải mount thiết bị đặc quyền và đã có xác nhận.
- `EXPOSE` khai báo port container lắng nghe — chỉ để tài liệu, không tự mở ra host; port map thật do compose/host quyết định.
- `CMD` chạy trực tiếp executable (exec form, mảng JSON), không qua shell wrapper trừ khi cần expand env — shell form nuốt signal, làm container không dừng gọn khi nhận `SIGTERM`.
- Không đóng gói file `.env`, key private, dump DB vào image.

## 3. Docker Compose orchestration

- Tách service theo trách nhiệm: database, backend, frontend, và các service phụ trợ (reverse proxy, admin tool). Mỗi service một container, không nhét nhiều process vào một container.
- Khai báo `depends_on` để định thứ tự khởi động, nhưng không dựa vào nó để chắc dependency đã ready — `depends_on` chỉ đảm bảo container start, không đảm bảo dịch vụ bên trong đã accept connection. Kết hợp `healthcheck` + `depends_on: condition: service_healthy` khi cần chắc chắn.
- Đặt `restart: unless-stopped` (hoặc `always` với dịch vụ hạ tầng) để service tự bật lại khi crash hoặc host reboot. Không đặt `restart: no` cho production.
- Đặt `container_name` cố định chỉ khi thật sự cần tham chiếu từ ngoài (script, log path); nếu để mặc định, compose sẽ sinh tên theo project prefix, giúp chạy nhiều instance song song.
- Không dùng version schema quá cũ; giữ file compose tương thích với Docker Engine đang chạy trên môi trường mục tiêu.
- Không đặt logic nghiệp vụ trong compose (ví dụ `command:` viết lại flow khởi động, `entrypoint:` override để chạy migration + app trong một shell). Migration là bước riêng (§8).

## 4. Cấu hình runtime & secret

- Toàn bộ config runtime đến từ biến môi trường: connection string DB, đường dẫn thiết bị, timeout, log level, feature flag.
- File `.env` chỉ dành cho local dev, không commit vào repo. Cung cấp `.env.example` liệt kê đủ biến bắt buộc, không có giá trị thật.
- Trong compose, dùng `${VAR:-default}` với default an toàn hoặc rỗng; default không được là credential thật. Production truyền biến qua env của host / orchestrator, không qua file compose commit trong repo.
- Không truyền secret qua command line (`--build-arg PASSWORD=...`) — sẽ nằm lại trong image history và log CI.
- Không log giá trị của biến env chứa secret. Không echo `.env` trong entrypoint.
- Xoay secret khi có nghi ngờ lộ, khi thành viên rời dự án, hoặc theo lịch định kỳ.

## 5. Volume & persistence

- Dữ liệu phải sống ngoài container: named volume cho database, bind mount cho file cấu hình đọc-only. Xoá container không được làm mất dữ liệu.
- Không mount thư mục source code vào container production để "hot reload" — chỉ dùng trong dev.
- Ghi log ra `stdout`/`stderr` để Docker log driver thu; không ghi log vào file bên trong container trừ khi có volume mount và có policy rotation.
- Backup volume DB định kỳ và verify restore ở môi trường tách rời trước khi tin. Backup không được test = không phải backup.

## 6. Networking & port exposure

- Chỉ expose port ra host những service cần truy cập từ ngoài. Database mặc định không expose ra host ở production — chỉ internal network của compose.
- Reverse proxy (nếu có) là điểm terminate TLS duy nhất. Backend nội bộ nói HTTP với proxy qua network riêng.
- Không map port đặc quyền (<1024) từ container ra trực tiếp; để proxy hoặc firewall handle.
- CORS ở backend phải giới hạn origin cụ thể ở production, không `*`. Đây là cấu hình runtime, đặt qua env, không hardcode.

## 7. Phần cứng & device passthrough

Đặc thù của dự án ECU: container phải chạm cổng serial thật hoặc PTY ảo.

- Với serial device thật: khai báo `devices: - "/dev/<device>:/dev/<device>"` và đảm bảo user trong container có quyền (thường là group `dialout` trên Linux). Không hardcode đường dẫn thiết bị — lấy từ biến env.
- Với PTY do host cấp (giả lập bằng `socat`): mount `/dev/pts` và thư mục chứa symlink (thường `/tmp`) vào container để cổng ảo ở host nhìn thấy được từ container.
- `privileged: true` là công cụ debug/dev tiện lợi nhưng bỏ mọi lớp cô lập. Ở production, thay bằng `cap_add` cụ thể (ví dụ chỉ thêm capability cần thiết cho device) và `devices:` liệt kê đúng thiết bị.
- Không mount toàn bộ `/dev` vào production. Nếu buộc phải vì thiết bị enum động, phải có ghi chú lý do và giới hạn network của container đó.
- Kiểm tra thiết bị tồn tại ở host trước khi start container — container start thành công không có nghĩa là thiết bị đã sẵn sàng.

## 8. Database migration

- Migration là bước tách biệt khỏi start app. Không nhét lệnh migration vào `CMD` cùng với app server — sẽ chạy lại mỗi lần restart và không control được thứ tự trong môi trường multi-instance.
- Chọn một trong hai chiến lược và giữ nhất quán:
  - One-shot migration container: một service phụ trợ chạy migration rồi exit; app service `depends_on` service này.
  - Manual step trong runbook: người deploy chạy lệnh migration explicit trước khi rollout app version mới.
- Migration phải backward-compatible với version cũ của app đang còn chạy trong lúc rollout: dùng pattern expand → migrate → contract. Không drop cột cùng lần rollout thêm cột.
- Không rollback DB bằng cách chạy migration ngược trên dữ liệu production khi chưa test — dữ liệu mới sinh giữa hai lần deploy có thể không tương thích.
- Với môi trường phát triển nhanh dùng auto-create schema (không alembic), phải khoá tính năng này ở staging/production và chuyển sang migration tool trước khi có dữ liệu thật.

## 9. Health check & readiness

- Phân biệt liveness (process còn sống) và readiness (dịch vụ đã sẵn sàng nhận request). Health check ở compose/orchestrator phải phản ánh readiness, không chỉ liveness.
- Endpoint health check kiểm tra ít nhất: kết nối DB, khả năng đọc config bắt buộc, trạng thái background thread quan trọng. Với backend ECU, có thể phơi thêm trạng thái cổng UART nhưng không để health fail chỉ vì UART chưa connect — UART là dependency runtime người dùng bật/tắt, không phải điều kiện app healthy.
- Health check phải nhanh (<1s ở điều kiện bình thường) và không tốn kém tài nguyên. Không truy vấn nặng, không gọi API ngoài.
- Health check không được yêu cầu auth — proxy/orchestrator gọi được, nhưng chỉ nghe trên internal network hoặc path riêng.
- `interval`, `timeout`, `retries`, `start_period` khai báo đủ để không đánh false unhealthy lúc app khởi động chậm.

## 10. Logging & observability

- Log ra `stdout`/`stderr` một dòng một event, format nhất quán (plaintext hoặc JSON) — chọn một, giữ toàn app.
- Không log secret, credential, token, connection string đầy đủ. Với payload phần cứng: log ở dạng hex có hướng và timestamp; log ở INFO cho sự kiện, WARNING cho drop/retry, ERROR cho fault.
- Cấu hình log driver ở compose/host để rotate log — Docker mặc định giữ log không giới hạn, sẽ đầy đĩa. Đặt `max-size`, `max-file` trong `logging` options.
- Metric/monitor tối thiểu: CPU/RAM của từng container, error rate của backend, độ dài queue background, số kết nối WebSocket đang mở, trạng thái kết nối phần cứng.
- Alert dựa trên triệu chứng người dùng thấy (error rate, latency), không chỉ dựa trên metric hạ tầng.

## 11. Rollback & recovery

- Trước mỗi release, phải trả lời được: rollback về version nào, bằng cách nào, mất bao lâu, có mất dữ liệu không.
- Rollback = tag/version cụ thể + config tương ứng của thời điểm đó. Không "rollback bằng cách sửa code lại và deploy" — chậm và không đảm bảo giống trạng thái cũ.
- Nếu release có migration DB, rollback không tự động rollback DB. Chuẩn bị hai kịch bản:
  - Migration là expand-only backward-compatible → rollback app an toàn.
  - Migration là destructive → phải có snapshot DB trước migration, restore là kịch bản riêng có runbook.
- Rollback không xoá volume, không format storage, không truncate log của lần deploy hỏng — bằng chứng để post-mortem.
- Định kỳ diễn tập rollback ở staging. Rollback chưa test = không tồn tại.

## 12. Release runbook

Mỗi lần deploy phải bám runbook, không tuỳ hứng:

1. Xác định artifact (tag image, version), config diff so với môi trường mục tiêu, migration cần chạy.
2. Backup volume DB (production) trước khi thay đổi schema.
3. Chạy migration bằng chiến lược đã chọn ở §8; xác nhận kết quả.
4. Rollout image mới; theo dõi health check chuyển sang healthy.
5. Smoke test flow chính: đăng nhập, gọi 1–2 endpoint quan trọng, mở WebSocket, thử connect/disconnect UART với PTY giả lập.
6. Theo dõi log, error rate, latency, resource usage trong khoảng thời gian đã thoả thuận trước khi tuyên bố deploy thành công.
7. Ghi audit trail: ai deploy, version nào, thời điểm, kết quả, sự cố nếu có.

## 13. Anti-pattern

- Đặt secret thật trong `docker-compose.yml` commit vào repo.
- Dùng `latest` cho base image hoặc image nội bộ.
- Chạy `docker system prune` / `docker volume prune` để "sửa lỗi lạ" mà không hiểu nguyên nhân — có thể xoá dữ liệu và volume của service khác.
- Xoá container/volume production để giải quyết bug — không có bằng chứng để post-mortem.
- Đặt `privileged: true` ở production chỉ vì "compose dev đang bật".
- Copy binary/artifact build local vào image thay vì build lại trong Docker.
- Sửa file trong container đang chạy production để hotfix — mất khi restart, không còn ở repo.
- Chạy hai process trong một container (app + cron, app + migration) bằng shell wrapper.
- Đặt CORS `*` ở production hoặc để CORS cấu hình bằng file commit trong repo.

## 14. Invariant

- Một image = một trách nhiệm, chạy một dịch vụ chính.
- Cấu hình khác nhau giữa các môi trường chỉ đến từ biến env / secret store, không từ image khác nhau.
- Dữ liệu người dùng và DB luôn ở volume/bind mount, không nằm bên trong lifetime của container.
- Container có thể bị giết và tạo lại bất cứ lúc nào; app phải chịu được điều đó.
- Mọi hành động deploy phải có audit trail: ai, khi nào, version gì, thay đổi gì.

## 15. Handoff

Report sau mỗi lần deploy phải nêu:

- Version/tag artifact đã deploy.
- Environment đích, khác biệt so với môi trường trước (config, migration).
- Runbook đã thực hiện, bước bị skip nếu có + lý do.
- Kết quả smoke test và các metric theo dõi.
- Sự cố phát sinh, biện pháp xử lý.
- Trạng thái rollback: đã kiểm tra khả năng rollback chưa, cụ thể tới version/tag nào.
