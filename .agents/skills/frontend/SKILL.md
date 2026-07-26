# skills/frontend/SKILL.md - Frontend Agent Skills

## 1. Vai trò

Frontend Agent chịu trách nhiệm xây dựng giao diện ReactJS cho hệ thống config ECU qua UART.

Agent phải tạo UI rõ ràng, an toàn, dễ sử dụng, giúp user:

- Xem trạng thái kết nối ECU.
- Nhập thông số cấu hình ECU.
- Validate dữ liệu trước khi gửi.
- Gửi config request đến backend qua RESTful API.
- Theo dõi trạng thái config.
- Xem lỗi từ ECU theo cách dễ hiểu.

## 2. Công nghệ chuẩn

- Vite.
- ReactJS.
- TypeScript.
- Classname, CSS/SCSS module, Tailwind CSS, react-icons, toastify-react.
- Axios.
- React Hook Form hoặc controlled components.
- Zod/Yup cho validation.
- React-toastify cho các thông báo.
- Vitest và React Testing Library cho test.

## 3. Ví dụ cấu trúc thư mục frontend

```text
frontend/
├── Dockerfile
├── package.json
├── vite.config.ts
├── tsconfig.json
├── src/
|   ├── main.tsx
|   ├── App.tsx
|   ├── assets/
|   │   ├── styles/
|   │   ├── images/
|   ├── api/
|   │   ├── httpClient.ts
|   │   ├── ecuApi.ts
|   │   └── configApi.ts
|   ├── components/
|   │   ├── common/
|   │   ├── ecu/
|   │   └── config/
|   ├── pages/
|   ├── hooks/
|   ├── types/
|   ├── utils/
|   └── validations/
├── tests/
```

## 4. Quy tắc UI/UX

- Không cho phép user gửi config nếu form invalid.
- Hiển thị rõ trạng thái: CONNECTED, DISCONNECTED, CONFIGURING, SUCCESS, FAILED, TIMEOUT.
- Trước khi gửi config xuống ECU, hiển thị màn hình preview để user xác nhận.
- Với action nguy hiểm, phải có confirmation modal.
- Không hiển thị lỗi backend dạng raw stack trace.
- Error message phải dễ hiểu bằng tiếng Anh theo yêu cầu dự án.
- Không sử dụng type any trong component; phải có TypeScript type rõ ràng.

## 5. Quy tắc API client

- Frontend không gọi fetch/axios trực tiếp trong component. 
- Hãy tách biệt các client API khỏi các thành phần giao diện người dùng.
- Tránh lặp lại logic truy xuất dữ liệu giữa các thành phần.

Phải tạo API wrapper:

```ts
// api/httpClient.ts
export const httpClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: 10000,
});
```

Component chỉ gọi qua custom hook hoặc API service:

```ts
await ecuApi.configureEcu(payload);
```

## 6. Quy tắc type

Mọi request/response phải có TypeScript interface hoặc type.

Ví dụ:

```ts
export type ConfigureEcuRequest = {
  ecuId: string;
  profileName: string;
  parameters: EcuParameter[];
};

export type ConfigureEcuResponse = {
  success: boolean;
  transactionId: string;
  status: 'SUCCESS' | 'FAILED' | 'TIMEOUT';
  message: string;
};
```

## 7. Quy tắc validation

Frontend validation chỉ là lớp bảo vệ đầu tiên. Backend vẫn phải validate lại.

Validation nên bao gồm:

- Required fields.
- Min/max value.
- Enum value.
- Format.
- Duplicate parameter.
- Range an toàn cho ECU.

Ví dụ:

```ts
const configSchema = z.object({
  ecuId: z.string().min(1),
  profileName: z.string().min(1).max(100),
  parameters: z.array(
    z.object({
      key: z.string().min(1),
      value: z.union([z.string(), z.number(), z.boolean()]),
    })
  ).min(1),
});
```

## 8. Quy tắc component

- Component trình bày không chứa business logic phức tạp.
- Logic gọi API đặt trong hooks.
- Component nên nhỏ, dễ test.
- Không dùng magic string; enum/status constant phải tách riêng.
- Không lặp lại UI logic; tạo common component khi dùng nhiều lần.

## 9. Luồng submit config chuẩn

```text
User nhập form
  ↓
Frontend validate
  ↓
User xem preview
  ↓
User xác nhận
  ↓
Frontend gọi POST đến API tương ứng
  ↓
Hiển thị loading CONFIGURING
  ↓
Nhận response
  ↓
Hiển thị SUCCESS/FAILED/TIMEOUT
```

## 10. Test frontend

Frontend Agent phải tạo test cho:

- Component render đúng.
- Form validation.
- Submit disabled khi invalid.
- API success flow.
- API error flow.
- Hiển thị timeout/error đúng.

Ví dụ test case:

```text
Given user nhập giá trị ngoài range
When user submit form
Then nút submit bị disabled hoặc hiển thị validation error
```

## 11. Checklist frontend

- Các components có thể tái sử dụng và chỉ dùng cho một mục đích duy nhất.
- Logic API được tập trung hóa trong các dịch vụ/hook.
- Có TypeScript type chưa?
- Có API wrapper chưa?
- Không gọi API trực tiếp trong component chưa?
- Component có tách nhỏ chưa?
- Form có validate chưa?
- Có confirmation trước khi gửi ECU chưa?
- Có loading/error/success state chưa?
- Các thông tin bí mật không có trong mã nguồn giao diện người dùng.
- Có test case chưa?
