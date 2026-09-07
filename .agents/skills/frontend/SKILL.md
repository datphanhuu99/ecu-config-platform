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

## 11. Kết nối ECU (đặc thù dự án — đọc trước khi sửa)

### 11.1 Một nguồn trạng thái duy nhất

Toàn bộ trạng thái đường UART nằm ở `useEcuConnection` (hook) và được bơm xuống cây component qua
`EcuConnectionProvider` (`src/contexts/EcuConnectionContext.tsx`), mount ở `main.tsx`.

- Component **không** gọi `ecuApi.getStatus()` trực tiếp; dùng `useEcuConnectionContext()`.
- Hook poll `GET /api/v1/ecu/status` mỗi 2 giây. **Chỉ một provider** → chỉ một poller. Đừng gọi
  `useEcuConnection()` lần thứ hai ở component khác, sẽ sinh thêm poller và trạng thái lệch nhau.
- Header (`App.tsx`) hiện pill trạng thái, màn hình **Parameters** điều khiển connect/disconnect —
  cả hai đọc cùng một context.

### 11.2 Không có "mock mode"

Backend chỉ có **một** transport: `UartClient` + pyserial nói với cổng serial thật. `MOCK_SERIAL` và
`MockUartClient` **đã bị gỡ bỏ**, `ecuApi.updateMockSettings()` cũng đã xoá (endpoint chưa từng tồn
tại). **Đừng thêm lại toggle mock, delay giả hay error-rate giả vào UI.**

Muốn chạy khi chưa có mạch: giả lập ở tầng cổng bằng `socat` + một script ECU cục bộ (không nằm
trong repo). Với frontend thì đó chỉ là một cổng serial bình thường — gõ `/tmp/ttyV0` vào ô
**"Connect to a port manually"**.

### 11.3 Danh sách port

`GET /api/v1/ecu/ports` chỉ trả về cổng OS enumerate được. Cổng ảo (PTY của socat), adapter từ xa,
`socket://` — đều **không** nằm trong đó. Vì vậy UI có 2 đường vào và cả hai đều bắt buộc:

1. Danh sách quét được + nút **Refresh**.
2. Ô nhập tay **"Connect to a port manually"**.

Port connect thành công được nhớ vào `localStorage` (`ecu.saved-ports`), kèm baudrate theo từng port
(`ecu.port-baudrates`) — vì mỗi ECU chạy ở một tốc độ cố định, baudrate thuộc về **cổng**, không phải
thuộc về màn hình. Port đã nhớ nhưng không quét thấy hiển thị nhãn `Saved · … · not detected`.

### 11.4 Những gì UI **không** được hứa

- **Connect thành công ≠ ECU đúng ở đầu dây.** `serial.Serial()` mở cổng được là thành công, kể cả
  khi baudrate sai hoàn toàn. Đừng viết copy kiểu "ECU ready" hay tự suy ra tình trạng mạch từ
  `status.connected`.
- **Gửi lệnh trả 200 ≠ ECU đã nhận.** Chưa có spec ACK/NACK, backend không chờ phản hồi. Toast phải
  nói đúng nghĩa ("Command sent"), không nói "ECU accepted".
- Vì vậy các state `CONFIGURING / SUCCESS / FAILED / TIMEOUT` ở §4 **chưa** triển khai được đầy đủ —
  chỉ hiện `CONNECTED` / `DISCONNECTED` và kết quả HTTP của lệnh gửi.

### 11.5 Hành động phá trạng thái phải hỏi trước

Connect sang cổng khác trong khi đang có link mở sẽ ngắt ECU hiện tại → `PortList` bật
`ConfirmDialog` "Switch port?". Mọi hành động cắt link/ghi đè cấu hình mới cũng phải theo pattern này.

## 12. RX Command — trạng thái hiện tại

Màn hình **RX Command** (`components/configure/ReceivingCommandConfig.tsx`) đã dựng xong phần UI và
gọi `/api/v1/rx-commands` qua `api/rxCommandApi.ts`, nhưng **backend chưa triển khai** nhóm endpoint
này. Mọi thao tác lưu/sửa/xoá sẽ nhận **404** — đây là việc còn thiếu ở backend, không phải bug UI.

Model dữ liệu (`types/index.ts`) khác chiều TX, đừng dùng nhầm:

| | TX (`Payload`) | RX (`RxPayload`) |
|---|---|---|
| Kích thước | `size` bắt buộc, tính bằng **byte**, nằm trên chính payload | `size` chỉ có khi `type = INPUT`; khi `SELECT` thì kích thước nằm ở **từng option** |
| Option | `PayloadOption` = cặp `name` + `value` (giá trị gửi đi) | `RxPayloadOption` = `name` + `size` (byte) + danh sách `bits` |
| Mức bit | không có | `RxPayloadOptionBit` = `name` + `start_bit` (0-based) + `length` (số bit) |

Quy tắc khi làm tiếp:

- Giữ đúng nguyên tắc **data-driven**: cách bóc byte/bit đọc từ cấu hình, **không** hardcode trong
  component (xem `CLAUDE.md`).
- Tách phần dựng form field/option ra component riêng như TX đang làm
  (`RxPayloadFieldCard.tsx`, `RxPayloadOptionRow.tsx`) — đừng nhồi hết vào `ReceivingCommandConfig`.
- Validate tổng số bit của một option không vượt quá `size * 8` (đã có helper `bitCapacityOf` trong
  `RxPayloadOptionRow.tsx`); backend vẫn phải validate lại.

## 13. Checklist frontend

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
- Trạng thái kết nối lấy từ `useEcuConnectionContext()` chứ không tự poll thêm chưa? (§11.1)
- Có vô tình thêm lại "mock mode" vào UI không? (§11.2 — không được)
- Copy có hứa quá điều backend đảm bảo được không? (§11.4)
