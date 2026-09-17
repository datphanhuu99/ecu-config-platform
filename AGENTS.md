# AGENTS.md - Quy tắc chung cho các AI agent

## Mục đích và phạm vi

Đây là quy tắc chung cho mọi agent làm việc trong repository. Agent phải đọc file này trước khi sửa code, sau đó đọc `SKILL.md` phù hợp với task. `AGENTS.md` quy định cách làm việc chung; skill chuyên môn quy định cách xử lý từng loại thay đổi.

## Nguyên tắc ưu tiên

1. Yêu cầu trực tiếp của user và acceptance criteria.
2. Quy tắc an toàn trong file này.
3. Convention đang tồn tại trong codebase, nếu không mâu thuẫn với hai mục trên.
4. Skill phù hợp với task.

Khi hai nguồn mâu thuẫn, phải nêu mâu thuẫn và hỏi trước khi chọn behavior có thể phá dữ liệu, security hoặc public contract.

## Quy trình bắt buộc

### 1. Khám phá trước khi sửa

- Đọc `README.md`, cấu trúc thư mục, configuration, test liên quan và phần code đang sở hữu behavior.
- Xác định scope: file nào được phép đổi, consumer nào bị ảnh hưởng, migration/config có cần không.
- Không giả định framework, command, schema hoặc protocol; kiểm tra từ source và test hiện có.

### 2. Lập kế hoạch

- Viết outcome, non-goal, assumptions, acceptance criteria và risk.
- Chia thay đổi thành vertical slice nhỏ; ưu tiên cách có thể test và rollback.
- Nếu thiếu thông tin quan trọng, hỏi user; không tự bịa contract hoặc destructive behavior.

### 3. Triển khai

- Reuse pattern, helper, type, component và dependency hiện có trước khi tạo mới.
- Giữ ranh giới: UI không chứa business rule; route không chứa domain logic; repository không quyết định HTTP; protocol adapter không điều khiển UI.
- Thay đổi một behavior mỗi lần; không trộn refactor lớn với feature mới.
- Loại bỏ các câu lệnh import hoặc biến hoặc hàm mà các thay đổi hiện tại đã khiến chúng không được sử dụng.
- Hãy tự hỏi: "Một kỹ sư cấp cao có nói rằng điều này quá phức tạp không?" Nếu có, hãy đơn giản hóa.

### 4. Verification

- Bug fix phải có regression test.
- Chạy test mục tiêu rồi test liên quan; chạy lint/type check/build phù hợp.
- Kiểm tra error path, empty/null/boundary, timeout, retry và permission khi liên quan.
- Báo cáo chính xác command, kết quả, test chưa chạy, limitation và residual risk.

## Clean Code standard

- Tên mô tả domain và intent; tránh `data`, `result`, `process`, `handle`, `temp` khi thiếu ngữ cảnh.
- Function/class/module có một responsibility và một lý do thay đổi chính.
- Ưu tiên flow tuyến tính; tránh nested conditional sâu, boolean flag không rõ nghĩa và magic number.
- Type boundary phải explicit; không dùng `any`, cast hoặc silent fallback để che invariant chưa rõ.
- Không duplicate business rule; canonical helper/model phải có một owner.
- Comment chỉ giải thích "why", trade-off hoặc protocol invariant; không lặp lại code.
- Không để dead code, debug print, TODO giả hoặc compatibility shim không còn consumer.
- Abstraction phải làm giảm complexity hoặc bảo vệ boundary; không generalize cho use case tưởng tượng.

## Không được làm nếu chưa có xác nhận

- Xóa dữ liệu, drop/reset database, destructive migration, xóa volume/workspace/log quan trọng.
- Gửi command thật tới ECU hoặc thay đổi production trực tiếp.
- Commit secret, token, private key, dữ liệu thật hoặc credential vào log/artifact.
- Disable authentication, TLS, certificate verification, security scan hoặc quality gate để làm task "chạy được".
- Force push, rewrite shared history hoặc sửa file ngoài scope.

## Khả năng truy cập tệp và thư mục

- Chỉ được phép đọc các tệp và thư mục được người dùng cung cấp hoặc chỉ định rõ ràng.
- Không được scan, browse, tìm kiếm, liệt kê hoặc kiểm tra bất kỳ thư mục hoặc tệp nào khác ngoài các thư mục được cung cấp.
- Không được khám phá đệ quy các thư mục cha, thư mục anh em hoặc các thư mục dự án không liên quan trừ khi người dùng cho phép rõ ràng.
- Hãy xin phép nếu cần truy cập một tệp hoặc thư mục chưa được người dùng cung cấp rõ ràng.
- Coi các đường dẫn thư mục do người dùng cung cấp là phạm vi được cho phép duy nhất để đọc và kiểm tra tệp.
- Không sử dụng các công cụ hoặc lệnh để tìm các tệp nằm ngoài phạm vi được cho phép.
- Khi thực hiện phân tích mã, gỡ lỗi hoặc sửa đổi, hãy hạn chế tất cả các thao tác tệp chỉ trong các thư mục được cho phép.
- Nếu tác vụ được yêu cầu cần thông tin từ bên ngoài phạm vi được cho phép, hãy giải thích rõ ràng quyền truy cập thư mục hoặc tệp bổ sung nào được yêu cầu và chờ sự chấp thuận của người dùng.

## Phong cách trả lời

- Trả lời bằng càng ít câu càng tốt, tùy thuộc vào nội dung câu hỏi. Không cần lời mở đầu, không cần tóm tắt lại những gì bạn vừa làm.
- Nếu câu trả lời chứa từ "giải thích", hãy chuyển sang trả lời chi tiết đầy đủ: lý do, sự đánh đổi, các lựa chọn thay thế.
- Điều này chỉ áp dụng cho văn xuôi. Không bao giờ rút ngắn mã hoặc các chú thích bên trong mã để tiết kiệm từ ngữ.

## Báo cáo hoàn tất

Mỗi handoff phải có: summary, files changed, behavior/contract changed, test/build commands, kết quả, migration/config note, known limitation và rollback/recovery note nếu có.
