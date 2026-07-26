## skills/documentation/SKILL.md - Documentation Agent Skills

## 1. Mục đích
Định nghĩa các nguyên tắc tài liệu hóa và theo dõi thay đổi nhằm hỗ trợ cộng tác trong nhóm và duy trì dự án lâu dài.

## 2. Phạm vi
- README của dự án và tài liệu kiến trúc
- Tài liệu hợp đồng API và tích hợp
- Changelog và ghi chú phát hành
- Quy ước viết commit message
- Tiêu chuẩn mô tả pull request
- Lưu trữ và vòng đời của tài liệu

## 3. Quy tắc
- Giữ tài liệu ngắn gọn, chính xác và dễ theo dõi
- Duy trì README luôn được cập nhật với hướng dẫn cài đặt, kiến trúc và quy ước
- Tài liệu hóa rõ ràng API, public interface và kỳ vọng khi tích hợp
- Theo dõi các thay đổi hiển thị với người dùng trong changelog hoặc ghi chú phát hành
- Viết commit message giải thích nội dung đã thay đổi và lý do thay đổi
- Thêm ghi chú về kiểm thử, xác minh và rollback trong mô tả PR khi phù hợp
- Lưu trữ tài liệu do con người viết và tài liệu được sinh tự động trong thư mục `docs/`
- Thêm metadata như ngày cập nhật gần nhất và phiên bản cho các tài liệu quan trọng

## 4. Thực hành Tài liệu hóa
- Sử dụng heading và đoạn văn ngắn để dễ đọc
- Sử dụng code block cho command, cấu hình và ví dụ
- Sử dụng bullet list cho các bước, yêu cầu và checklist
- Thêm ví dụ request/response trong tài liệu API
- Giữ tài liệu đồng bộ với implementation hiện tại và cập nhật tài liệu khi có thay đổi

## 5. Theo dõi Thay đổi
- Duy trì changelog hoặc tài liệu ghi chú phát hành cho các cập nhật hiển thị với người dùng
- Sử dụng tham chiếu issue hoặc ticket khi phù hợp
- Bao gồm tóm tắt ngắn, tác động và ghi chú kiểm thử cho mỗi thay đổi
- Tài liệu hóa rõ ràng các breaking change

## 6. Checklist
- README bao gồm hướng dẫn cài đặt, kiến trúc và quy ước
- Kỳ vọng về API được tài liệu hóa
- Các thay đổi được theo dõi trong changelog hoặc ghi chú
- Commit message rõ ràng và có mục đích
- Mô tả PR giải thích ý định và cách kiểm thử
- Tài liệu được lưu trữ trong thư mục `docs/`
- Tài liệu được cập nhật khi code liên quan thay đổi
