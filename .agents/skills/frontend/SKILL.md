---
name: frontend
description: Phát triển React/Vite frontend giao tiếp với backend REST API, WebSocket và giao diện cấu hình ECU.
---

# Frontend Engineering

## Discovery

Đọc routing, component structure, state management, API client, environment config, styling convention và test setup. Kiểm tra response schema và WebSocket event contract trước khi sửa UI.

Skill này gộp hai skill trước đây (`frontend` + `frontend_ui`) thành một, vì cùng nói về `frontend/`. Gồm hai phần độc lập, không chồng chéo:

- **Phần I** (mục 1–11): kiến trúc, API client, type, validation, test — trả lời "code đặt ở đâu, gọi API thế nào".
- **Phần II** (mục D1–D14): design system — trả lời "trông như thế nào, dùng token/class nào". Mục trong Phần II đánh số riêng có tiền tố `D` (`D1`, `D2`...) để không trùng với Phần I khi cả hai cùng nằm một file.

Tài liệu liên quan:

| File | Vai trò |
|---|---|
| `docs/design/frontend-design-system.md` | Catalog chi tiết từng component (props, class, ví dụ) — bổ sung cho Phần II, không lặp lại nội dung |
| [DESIGN.md](DESIGN.md), [DESIGN-vercel.md](DESIGN-vercel.md) (cùng thư mục) | Tài liệu **cảm hứng** (phân tích Ollama, Vercel). Không phải spec thi hành — xem §D11 |

---
---

# Phần I — Kiến trúc & quy tắc code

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

Đã cài và đang dùng (`frontend/package.json`):

- Vite + ReactJS + TypeScript.
- `classnames` (dùng qua `classnames/bind`) + CSS/SCSS Modules — xem Phần II §D8, §D9.
- `axios` — qua wrapper `api/httpClient.ts`, không gọi trực tiếp trong component.
- `lucide-react` cho icon (**không** phải `react-icons`).
- `react-toastify` cho thông báo.
- `zod` cho validation — schema ở `src/validations/`, xem §7. Chốt Zod thay vì Yup vì suy ra type trực tiếp từ schema (`z.infer`), khớp codebase TypeScript-first.
- Form: controlled components (`useState` + `onChange`) — **không** dùng React Hook Form.

Chuẩn đã chốt nhưng **chưa cài**, phải cài khi bắt đầu dùng:

- **Vitest + React Testing Library** cho test. Xem §10 — hiện chưa có test nào trong `frontend/`.

Không dùng (từng ghi trong bản cũ của file này, đã bỏ): Tailwind CSS — styling đi theo CSS Modules + design token, xem Phần II.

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

## 7. Quy tắc validation — dùng Zod

Frontend validation chỉ là lớp bảo vệ đầu tiên. Backend vẫn phải validate lại độc lập bằng Pydantic (hai lớp không tự đồng bộ với nhau, đổi ràng buộc một bên phải sửa cả hai).

**Zod là thư viện validation chuẩn của dự án** (chốt tại `AGENTS.md` §4.1, thay cho "Zod hoặc Yup"). Lý do chọn Zod thay Yup: suy ra type trực tiếp từ schema bằng `z.infer<typeof schema>`, khớp codebase TypeScript-first hiện tại; Yup phải khai báo type riêng, dễ lệch khi sửa schema.

**Mọi schema nằm trong `src/validations/`**, đặt tên theo domain ([txCommand.ts](../../../frontend/src/validations/txCommand.ts) — schema + type form của TX command). Không viết schema rải rác trong file component.

Validation nên bao gồm:

- Required fields.
- Min/max value.
- Enum value.
- Format.
- Duplicate parameter.
- Range an toàn cho ECU.

### 7.1 Năm quy tắc riêng của dự án này

1. **Tái dùng hàm tính giới hạn trong `utils/`, không chép công thức vào schema.** Giới hạn giá trị payload phụ thuộc số byte (`maxValueForSize(size)` = `2^(8·size) - 1`) — đã có sẵn ở [hexUtils.ts](../../../frontend/src/utils/hexUtils.ts). Schema gọi lại hàm đó, không viết `Math.pow(2, size * 8) - 1` lần nữa (công thức này từng bị chép tay lặp ở 3 nơi, đã gộp lại — đừng tái lặp).

2. **Ràng buộc phụ thuộc field khác dùng `.superRefine()`.** Max value của một payload field phụ thuộc `size` do chính field đó chọn trong cùng object, nên không khai báo tĩnh được bằng `.max()`. Xem `payloadFieldSchema` trong [validations/txCommand.ts](../../../frontend/src/validations/txCommand.ts).

3. **Type form suy ra từ schema bằng `z.infer`, không khai báo tay song song.** `FieldForm`/`OptionForm` được `export` từ `validations/txCommand.ts` (`z.infer<typeof payloadFieldBaseSchema>`), rồi `PayloadFieldCard.tsx`/`PayloadOptionRow.tsx` re-export lại để giữ nguyên đường import cũ. Thêm field mới ⇒ sửa schema, type tự theo — không có chỗ thứ hai để quên cập nhật.

4. **State vẫn giữ kiểu `string`, Zod không đổi điều đó.** Mọi input là controlled component nên `size`/`value`/option `value` đều lưu `string` (khớp cả DTO backend). Schema nhận `z.string()` rồi tự `parseInt`/`Number` bên trong refine — **không** dùng `z.coerce.number()` ở tầng shape, vì output của schema sẽ đổi kiểu và lệch với state. Việc lọc ký tự lúc gõ (`e.target.value.replace(/[^0-9]/g, '')`) là **UX-level, giữ nguyên**, không thay bằng Zod.

5. **Thứ tự khai báo key trong schema quyết định lỗi nào hiện ra.** Zod parse key theo đúng thứ tự định nghĩa trong shape và gom mọi issue lại; UI chỉ lấy `issues[0]`. Nên `txCommandFormSchema` khai báo `name` → `idInput` → `fields` khớp thứ tự người dùng đọc form từ trên xuống. Tương tự, trong `superRefine` mỗi nhánh `return` ngay sau `addIssue` để một field chỉ báo lỗi đầu tiên của nó. Đổi thứ tự key = đổi thông báo người dùng thấy, dù logic vẫn "đúng".

### 7.2 Hiển thị lỗi

Chỉ hiện **một** lỗi đầu tiên qua `toast.warning()`. `.safeParse()` trả về mảng `error.issues` — dùng helper `firstIssueMessage(error)` trong `validations/txCommand.ts` để lấy `issues[0].message`, đừng đổ hết mọi lỗi ra cùng lúc.

```ts
const parsed = txCommandFormSchema.safeParse({ name, idInput, fields });
if (!parsed.success) {
  toast.warning(firstIssueMessage(parsed.error));
  return;
}
```

### 7.3 Ví dụ schema tổng quát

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
| Mức bit | không có | `RxPayloadOptionBit` = `name` + `start_bit` (0-based). Mỗi entry là **đúng 1 bit**, không có `length`; `start_bit` do UI gán theo vị trí row |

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
- Validate mới có viết bằng Zod schema không (không viết tay regex/`parseInt` rời rạc)? Schema có tái dùng `maxValueForSize()` thay vì chép công thức không? (§7)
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

---
---

# Phần II — Design System (UI)

Quy định **cách trình bày** giao diện ECU Config Platform, dựa trên đúng những gì `frontend/src` đang triển khai (không phải bản thiết kế BMW M/motorsport cũ — đã bị bỏ hoàn toàn, xem §D11). Các mục `§DN` dưới đây chỉ tham chiếu nội bộ Phần II.

## D1. Nguyên tắc nền

Hệ thống hiện tại gồm hai mode: canvas trắng (light) / gần đen (dark), chữ đen/trắng tương phản cao, thẻ phẳng viền hairline 1px, bo góc vừa phải, và đúng **một** màu accent xanh dương dùng cho focus/hover — không có màu thương hiệu thứ hai.

Bốn quy tắc bất biến:

1. **Không hardcode hex, không hardcode px rời rạc cho màu/spacing/radius.** Mọi giá trị phải là `var(--token)` khai báo trong `:root` của [frontend/src/assets/styles/global.scss](../../../frontend/src/assets/styles/global.scss). Hiện còn vài chỗ vi phạm (§D10) — đó là nợ cần dọn, không phải mẫu để copy tiếp. Ngoại lệ hợp lệ duy nhất: màu bên trong `.log-terminal` (xem §D2) — bề mặt đó luôn tối bất kể theme, nên **không** được dùng token đảo theo theme ở đó.
2. **Light/dark không tách file, không tách class.** Cùng một class dùng ở cả hai theme; theme chỉ đổi **giá trị** của token trong `:root[data-theme='dark']` (và `prefers-color-scheme: dark` khi người dùng chưa chọn thủ công). Không bao giờ viết `if (theme === 'dark') return <div className="dark-card">`.
3. **Card phẳng: hairline 1px + bo góc, không shadow trang trí.** Độ sâu đến từ bậc surface (`--canvas` → `--surface-soft` → `--surface-card` → `--surface-elevated`) và viền `--hairline`. Shadow chỉ dùng cho lớp nổi thật sự (dropdown, dialog, tooltip, toast) — xem §D5 Elevation.
4. **Một accent duy nhất.** `--accent` (xanh dương `#0070f3`) chỉ xuất hiện ở focus ring và các điểm nhấn rất hẹp. Hành động chính (`.btn-primary`) dùng `--ink` (đen/trắng đảo theo theme), không dùng accent làm nền nút.

---

## D2. Token — không bao giờ hardcode hex

Toàn bộ token là CSS custom properties khai báo trong `:root` (light) và mixin `dark-theme-vars` (dark) của [global.scss](../../../frontend/src/assets/styles/global.scss).

```scss
/* Surface (light → dark) */
--canvas          #ffffff → #0a0a0a
--surface-soft    #fafafa → #171717
--surface-card    #ffffff → #0a0a0a
--surface-elevated #fafafa → #262626
--surface-dark    #000000 → #171717   /* log terminal */
--sidebar-bg      #ffffff → #151515

/* Text */
--ink        #000000 → #ffffff   /* heading, giá trị chính, nút primary text (đảo) */
--on-primary #ffffff → #000000   /* chữ trên nền --ink */
--ink-deep   #171717 → #f2f2f2   /* hover state của --ink */
--body-strong #444444 → #e5e5e5
--body        #666666 → #a3a3a3
--muted       #999999 → #737373

/* Hairline */
--hairline        #eaeaea → #2e2e2e
--hairline-strong #d9d9d9 → #404040

/* Accent & semantic */
--accent      #0070f3 (không đổi theo theme)
--focus-ring  rgba(0,112,243,.2) → rgba(148,163,184,.2)
--success     #10b981 → #22c55e
--error       #ee0000 → #f87171
--warning     #f5a623 → #fbbf24

/* Bo góc */
--rounded-none 0px  --rounded-sm 6px  --rounded-md 8px  --rounded-lg 12px  --rounded-full 9999px

/* Spacing (không đều bước, dùng nguyên trạng) */
--space-xs 8px  --space-sm 12px  --space-md 16px  --space-lg 24px  --space-xxl 32px

/* Font */
--font-mono ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace
```

**Quy tắc:** cần một giá trị chưa có token → thêm token vào `:root` (và giá trị dark tương ứng vào `dark-theme-vars`) trước, không viết hex tại chỗ dùng.

**Không thêm màu thương hiệu mới.** Bảng màu đóng: ink + surface ladder + accent + semantic (success/error/warning). Cần phân biệt trạng thái mới thì dùng bậc surface hoặc bậc text, không thêm hue.

### Ngữ nghĩa màu đã chốt

| Ý nghĩa | Token |
|---|---|
| Hành động chính (nút Save, Connect, Send) | nền `--ink`, chữ `--on-primary` |
| Kết nối / thành công / DATA hợp lệ | `--success` |
| Lỗi / xoá / disconnect | `--error` |
| Cảnh báo (field trống, override khác default) | `--warning` |
| Giá trị byte trong DATA, log | `--font-mono` |
| Nhãn phụ, placeholder, meta | `--muted` hoặc `--body` |
| Focus ring mọi input/select | `--accent` viền + `--focus-ring` glow (animation `focusRing`) |

### Ngoại lệ có chủ đích: màu trong `.log-terminal`

`.log-terminal` (Console log ở Dashboard) luôn nền `--surface-dark` — **tối ở cả hai theme**, không đảo theo `data-theme`. Vì vậy chữ bên trong nó **không được** dùng token đảo theo theme (`--ink`, `--body-strong`...) — ở light mode những token đó hoá đen, sẽ vô hình trên nền đen. Thay vào đó dùng hex cố định, chọn để luôn đọc được trên nền tối:

| Class | Màu | Ở đâu |
|---|---|---|
| `.log-dir.log-tx` | `#38bdf8` (xanh) | `DashboardPage.module.scss` |
| `.log-dir.log-rx` | `#10b981` (xanh lá) | `DashboardPage.module.scss` |
| `.log-data` | `#e2e8f0` | `DashboardPage.module.scss` |
| `.no-logs` | `#64748b` | `DashboardPage.module.scss` |
| `.log-time` | `--muted` (chấp nhận được — cả hai giá trị theme đều là xám sáng trên nền đen) | `global.scss` |

**Lịch sử:** `global.scss` từng có thêm bộ `.log-tx`/`.log-rx`/`.log-error` (trắng/xám/đỏ) — đã xoá vì là code chết: `ConsoleLog.tsx` gọi `cx('log-dir', 'log-tx')` với `cx` bind vào `DashboardPage.module.scss`, module này cũng khai báo `log-tx` (bên trong selector ghép `.log-dir.log-tx`) nên CSS Modules localize luôn tên đó — bản trong `global.scss` không bao giờ được áp dụng (đúng lỗi mô tả ở §D8.2). Bài học: khi thêm class mới trong module, kiểm tra tên đó có trùng với thứ đang kỳ vọng rơi về `global.scss` không.

**Nợ còn lại (không nhân rộng):** `ConnectionStatus.tsx` không còn hex rời. Không có hex hardcode nào khác ngoài bảng `.log-terminal` ở trên và variant `.btn-confirm.danger` (`color: #ffffff` cố định trên nền `--error` — cũng chủ đích, vì `--on-primary` sẽ sai theo theme ở đây).

---

## D3. Dark mode — cơ chế bắt buộc

- Theme lưu ở `localStorage['ecu-config-theme']`, áp bằng `document.documentElement.setAttribute('data-theme', 'light'|'dark')`. Hook duy nhất: [useTheme.ts](../../../frontend/src/hooks/useTheme.ts).
- [index.html](../../../frontend/index.html) có script inline set `data-theme` **trước paint đầu tiên** để tránh flash sai theme — không xoá.
- Không set `data-theme` khi người dùng chưa chọn thủ công → theo `prefers-color-scheme` của OS (xem CSS `@media` guard `:root:not([data-theme='light'])`).
- Component **không bao giờ** tự rẽ nhánh theo `theme` để đổi màu/class — chỉ token đổi. Nút toggle theme trong [App.tsx](../../../frontend/src/App.tsx) dùng class `.theme-toggle` trong `App.module.scss` (nền/viền/hover đều là token cố định, không rẽ nhánh JS) — tra đây làm mẫu khi cần một control đổi hình theo theme.

---

## D4. Typography

Font: **Google Sans** (self-host qua `@font-face` trong global.scss, weight 400/500/600/700), fallback `system-ui, -apple-system, 'Segoe UI', Arial, sans-serif`. Không nạp font thứ hai cho UI. Dữ liệu kỹ thuật (byte DATA, log) dùng `--font-mono`.

| Vai trò | Spec |
|---|---|
| Page/card title (`.card-title`) | 1.25rem (20px) / 500 |
| Section heading nhỏ (sidebar logo) | 1.25rem / 600 |
| Nhãn form (`.form-group label`) | 0.85rem / 500, màu `--body-strong` |
| Body / input / button | 0.85–0.9rem / 400–500 |
| Caption, meta, hint | 0.75–0.8rem / 400, màu `--muted` |
| Byte DATA, log, sequence | `--font-mono`, thường 0.85rem |

Không có bậc UPPERCASE + letter-spacing bắt buộc trong hệ thống hiện tại (khác bản thiết kế BMW M cũ). Chữ hoa chỉ dùng cho giá trị nghiệp vụ thật sự là hoa (`CONNECTED`, `DISCONNECTED`, hướng log `TX`/`RX`), không dùng làm quy ước trình bày nhãn.

**Opcode nhập bằng số thập phân (decimal), ở cả TX lẫn RX.** Cột `opcode` trong database là `integer`, nên ô nhập của `TxCommandPage.tsx` và `RxCommandPage.tsx` đều nhận số thập phân 0-255 (ví dụ `161`, không phải `A1`/`0x1A`) và lọc ký tự không phải chữ số ngay khi gõ — người dùng không phải quy đổi tay. Quy tắc dùng chung nằm ở [validations/opcode.ts](../../../frontend/src/validations/opcode.ts) (`MAX_OPCODE`, `isValidOpcode`, `INVALID_OPCODE_MESSAGE`); cả zod schema của TX lẫn validate thủ công của RX đều gọi lại, **không** chép lại regex hay hằng 255.

Ngược lại, chỗ **hiển thị** một opcode đã lưu thì dùng hex 1 byte (`0x{toHexString(c.opcode, 2)}`, class `.cmd-hex`) ở danh sách command của cả ba trang TX/RX/Sending, vì đó là dạng byte đi trên frame và khớp với log console. Ô tìm kiếm nhận cả hai: gõ `161` hay `a1` đều ra cùng command. Frame thật trong `frameBuilder.ts` luôn là hex — lớp nhập liệu không ảnh hưởng tới định dạng frame.

---

## D5. Bo góc & Elevation

| Token | Giá trị | Dùng cho |
|---|---|---|
| `--rounded-sm` | 6px | badge, chip, nút icon nhỏ |
| `--rounded-md` | 8px | input, select, button, dialog icon |
| `--rounded-lg` | 12px | card, dialog, dropdown panel, field block |
| `--rounded-full` | 9999px | avatar tròn, pulse-dot |

Elevation chỉ có 3 mức, không dùng tuỳ tiện:

1. **Flat** — card, input: viền `--hairline` 1px, không shadow.
2. **Nổi nhẹ** — dropdown options (`CustomSelect`), tooltip bubble (`Tooltip`, portal vào `document.body`): viền + `box-shadow: 0 4px 16px rgba(0,0,0,.12)` (light) hoặc tương đương tối hơn.
3. **Modal** — `ConfirmDialog`: backdrop `rgba(0,0,0,.45)` + `box-shadow: 0 8px 32px rgba(0,0,0,.2)`, animation `dialogPop`.

Không thêm mức thứ 4. Không dùng shadow màu (glow) ngoài toast (xem §D6).

---

## D6. Component chuẩn

Danh sách đầy đủ (props, variant, class) ở [docs/design/frontend-design-system.md](../../../docs/design/frontend-design-system.md). Ở đây chỉ chốt **thành phần dùng lại** — trước khi viết input/dropdown/nút mới, phải dùng component/class sau, không viết lại:

| Loại | Dùng | File |
|---|---|---|
| Text input | `<input className={cx('form-control')}>` | class global, `global.scss` |
| Textarea auto-resize | `<textarea>` + hook `useAutoResizeTextarea` | [useAutoResizeTextarea.ts](../../../frontend/src/hooks/useAutoResizeTextarea.ts) |
| Dropdown / select | `<CustomSelect>` — **không dùng `<select>` gốc, không tự dựng dropdown mới** | [CustomSelect.tsx](../../../frontend/src/components/common/CustomSelect.tsx) |
| Bộ đếm số (byte size...) | `<NumberStepper>` | [NumberStepper.tsx](../../../frontend/src/components/common/NumberStepper.tsx) |
| Hộp thoại xác nhận | `<ConfirmDialog>` | [ConfirmDialog.tsx](../../../frontend/src/components/common/ConfirmDialog.tsx) |
| Tooltip hover (portal, tự lật hướng) | `<Tooltip>` | [Tooltip.tsx](../../../frontend/src/components/common/Tooltip.tsx) |
| Toast thông báo | `react-toastify`, style ghi đè trong `global.scss` (`.Toastify__*`) | — |
| Nút | `.btn` + `.btn-primary` / `.btn-secondary` / `.btn-dashed` | `global.scss` |
| Nút chỉ có icon | `.btn` + variant + `.btn-icon` (vuông 36px) hoặc `.btn-icon-sm` (chỉ thu padding) | `global.scss` |
| Card | `.card` + `.card-title` | `global.scss` |
| Header trong card | `.card-header-row` (+ `.spread` để đẩy actions sang phải) + `.card-header-actions`; tự bỏ `margin-bottom` của `.card-title` bên trong | `global.scss` |
| Ô tìm kiếm có icon | `.search-wrap` + `<Icon className={cx('search-icon')}>` + `.form-control` — wrapper tự thụt `padding-left` cho input | `global.scss` |
| Trạng thái rỗng của list | `.list-empty` (+ `.italic` khi là câu gợi ý) | `global.scss` |
| Chữ phụ / mờ | `.muted-text` | `global.scss` |
| Pill trạng thái | `.status-pill` + `.status-connected`/`.status-disconnected` | `global.scss` |
| Log console | `.log-terminal` + `.log-entry` + `.log-dir.log-tx`/`.log-dir.log-rx` | `global.scss` + `DashboardPage.module.scss` (xem §D2) |

`CustomSelect` khác với ghi chú cũ trong Q&A/§D14 (bản trước dùng `<select>` gốc) — **đã đổi sang dropdown tự dựng** vì cần kiểm soát style trên cả hai theme và style option list. Khi thêm dropdown mới, tái dùng `CustomSelect`, không viết `<select>` gốc mới.

**`Tooltip` render qua `createPortal` vào `document.body`, không nằm trong luồng DOM tại chỗ gọi.** Lý do: các dòng payload trong `SendingPage` nằm trong container `overflow-y: auto` (`.payload-fields-list`), một tooltip absolute-trong-luồng sẽ bị scroll container cắt mất. `Tooltip` tự đo `getBoundingClientRect()` của trigger, tính toạ độ `fixed`, và tự lật xuống dưới (`below: rect.top < 80`) khi không đủ chỗ phía trên. Đây là component duy nhất dùng `createPortal` trong app — nếu cần dựng thêm UI nổi phải thoát khỏi scroll container (menu ngữ cảnh, popover...), tham khảo pattern này trước khi tự viết mới.

---

## D7. Hợp đồng bất khả xâm phạm: tên class

**Tên class mang ngữ nghĩa state là API giữa SCSS và TSX. Đổi giá trị được, đổi tên thì không** — TypeScript không báo lỗi khi class bị đổi tên mà quên sửa chỗ dùng, đây là chế độ lỗi nguy hiểm nhất của codebase này.

Danh sách class state — **không được rename**:

| Class | Sinh ra ở | Ý nghĩa |
|---|---|---|
| `.sidebar-btn.active` | [App.tsx](../../../frontend/src/App.tsx) | Tab điều hướng đang mở |
| `.selectable-cmd.selected` | [SendingPage.tsx](../../../frontend/src/pages/SendingPage.tsx) | Command đang chọn |
| `.field-block-header.collapsed` / `.field-block-body.collapsed` | [PayloadFieldCard.tsx](../../../frontend/src/components/configure/PayloadFieldCard.tsx) | Khối payload đang gập |
| `.status-connected` / `.status-disconnected` | [ConnectionStatus.tsx](../../../frontend/src/components/dashboard/ConnectionStatus.tsx) | Trạng thái cổng UART |
| `.log-dir.log-tx` / `.log-dir.log-rx` | [ConsoleLog.tsx](../../../frontend/src/components/dashboard/ConsoleLog.tsx) | Hướng gói tin — **ghép chuỗi động**: `` cx('log-dir', `log-${direction.toLowerCase()}`) ``. Chỉ tồn tại trong `DashboardPage.module.scss`, xem §D2 |
| `.trigger.open` / `.trigger.disabled`, `.chevron.open`, `.option.selected` | [CustomSelect.tsx](../../../frontend/src/components/common/CustomSelect.tsx) | Trạng thái dropdown mở/khoá/chọn |
| `.stepBtn:disabled` (chạm min/max) | [NumberStepper.tsx](../../../frontend/src/components/common/NumberStepper.tsx) | Giới hạn tăng/giảm |
| `.icon.danger` / `.btn-confirm.danger` | [ConfirmDialog.tsx](../../../frontend/src/components/common/ConfirmDialog.tsx) | Biến thể xác nhận nguy hiểm (xoá) |
| `.tooltip-bubble.below` | [Tooltip.tsx](../../../frontend/src/components/common/Tooltip.tsx) | Bubble lật xuống dưới trigger khi không đủ chỗ phía trên (`rect.top < 80`) |
| `.field-block.dragging` / `.field-block.drag-over` | [PayloadFieldCard.tsx](../../../frontend/src/components/configure/PayloadFieldCard.tsx) | Khối payload đang được kéo / đang là đích thả. Định nghĩa trong `CmdConfigPage.module.scss` |
| `.Toastify__toast--success/error/warning/info` | react-toastify, override trong `global.scss` | Loại toast — quyết định `--toast-accent` |

`.log-*` là trường hợp nặng nhất: tên class được **ghép từ dữ liệu backend** (`direction`). Backend thêm hướng mới ⇒ phải thêm rule `.log-dir.log-<hướng>` tương ứng trong `DashboardPage.module.scss` — **không** thêm vào `global.scss` (sẽ bị shadow im lặng, xem §D2).

**Đã gỡ khỏi bảng này:** `.inner-tab-btn.active`/`.inner-tabs-navigation` (từng ở `CmdConfigPage.tsx`) — file đó đã bị xoá, thay bằng hai trang riêng `TxCommandPage.tsx`/`RxCommandPage.tsx` (không còn tab con lồng bên trong một trang). Rule CSS tương ứng trong `CmdConfigPage.module.scss` (`.inner-tabs-navigation`, `.inner-tab-btn`, `@keyframes tabUnderline`) hiện là code chết — không dùng ở đâu, có thể xoá khi dọn file đó, không phải cấm dùng lại tên class này cho việc khác.

---

## D8. Cơ chế CSS Modules ở project này — đọc kỹ

Codebase dùng `classnames/bind`:

```ts
const cx = classNames.bind(styles);
```

`cx('foo')` trả về `styles['foo']` **nếu có**, ngược lại trả về đúng chuỗi `'foo'`.

Hệ quả bắt buộc phải nắm:

1. **Class global dùng được trong mọi component** dù `cx` bind vào module nào — vì không tìm thấy trong module thì nó rơi về chuỗi thô, khớp `global.scss`. Đây là lý do `cx('card')`, `cx('btn')` chạy ở mọi nơi.

2. **Trùng tên = class global bị vô hiệu, im lặng.** Nếu định nghĩa `.card` trong cả `global.scss` và một module, `cx('card')` trả về tên đã hash → chỉ rule trong module áp dụng. **Trùng tên xảy ra cả khi class chỉ xuất hiện trong một selector ghép** (`.log-dir.log-tx` vẫn khiến `log-tx` bị localize) — đây là lỗi thật đã xảy ra trong repo, xem §D2. Nên: **không định nghĩa lại tên class global trong module, kể cả trong selector ghép.**

3. **Muốn module ghi đè global, phải nâng specificity bằng `:global()`.** Cả hai đều là single-class (0,1,0) nên kết quả phụ thuộc thứ tự inject — không đáng tin. Cách đúng:

```scss
/* Sai: ngang specificity với .btn-delete trong global.scss (nếu có) */
.btn-delete { color: var(--error); }

/* Đúng: (0,2,0), thắng chắc chắn */
:global(.btn).btn-delete { color: var(--error); }
```

4. **`global.scss` import trước `App.tsx`** trong [main.tsx](../../../frontend/src/main.tsx) để base layer nằm dưới. Giữ nguyên thứ tự này.

5. `global.scss` **không phải** CSS module → không dùng `:global()` trong đó. Viết selector trực tiếp, kể cả khi override thư viện (`.Toastify__toast`).

---

## D9. Vị trí file `.module.scss` — tập trung, không co-location

**Quy tắc hiện hành (chỉ đạo của team):** mọi `.module.scss` nằm trong `frontend/src/assets/styles/`, **không** đặt cạnh file `.tsx` của component sở hữu nó.

- Style dùng chung cho cả một khu vực trang (nhiều component cùng import) → đặt phẳng trong `assets/styles/` — ví dụ `CmdConfigPage.module.scss` (dùng bởi `TxCommandPage.tsx`, `RxCommandPage.tsx`, `PayloadFieldCard.tsx`, `PayloadOptionRow.tsx`), `DashboardPage.module.scss`, `SendingPage.module.scss`, `App.module.scss`.
- Style riêng của từng component tự chứa trong `components/common/` → đặt trong `assets/styles/common/`, giữ tên file trùng tên component: `ConfirmDialog.module.scss`, `CustomSelect.module.scss`, `NumberStepper.module.scss`, `Tooltip.module.scss`. Component `.tsx` vẫn nằm ở `components/common/`, chỉ có `.module.scss` chuyển sang `assets/styles/common/`; import path trong `.tsx` là `'../../assets/styles/common/<Tên>.module.scss'`.
- Có khu vực component mới cần style riêng (ví dụ sau này `components/configure/` có style không dùng chung) → tạo subfolder tương ứng trong `assets/styles/` (ví dụ `assets/styles/configure/`), theo đúng tinh thần `common/` ở trên — không đặt cạnh `.tsx`.

**Vì mất tín hiệu vị trí, phải bù bằng việc kiểm tra thủ công:** trước đây nhìn vào chỗ file `.module.scss` nằm là biết ngay nó thuộc riêng 1 component hay dùng chung nhiều nơi. Giờ tất cả nằm chung `assets/styles/`, không còn suy ra được điều đó từ vị trí — **trước khi sửa/xoá một class trong bất kỳ file nào ở `assets/styles/`, phải grep xem có bao nhiêu `.tsx` import file đó** (`grep -rl "TênFile.module.scss" frontend/src`), rồi mới sửa. Bỏ qua bước này chính là cách bug shadow `.log-tx`/`.log-rx` ở §D2 đã xảy ra.

---

## D10. Zero inline style — đã đạt, phải giữ

`grep -rn "style={{" frontend/src/` hiện trả về **đúng 1 chỗ** — `Tooltip.tsx`. Đây là quy tắc **đang giữ được**, không còn là nợ:

- Không thêm `style={{...}}` mới — chuyển thành class trong module SCSS tương ứng (đặt theo quy tắc §D9), hoặc dùng class global có sẵn ở §D6.
- **Ngoại lệ hợp lệ duy nhất:** giá trị chỉ biết được lúc chạy, không thể viết trước vào CSS — `Tooltip.tsx`: `style={{ top: coords.top, left: coords.left }}`, toạ độ `fixed` tính từ `getBoundingClientRect()` của trigger.
- **Trạng thái boolean không phải ngoại lệ.** `isDragging`/`isDragOver` trong `PayloadFieldCard.tsx` từng viết bằng inline style, nay là class `.field-block.dragging` / `.field-block.drag-over` (§D7) — mọi state bật/tắt đều map được sang class, đi qua `cx('base', { 'state': cond })`. Chỉ giá trị liên tục tính runtime mới được inline.

Icon lucide nhận `className`, không nhận màu qua prop `color` — dùng `className` cho cả vị trí lẫn màu (`.search-icon`, `.empty-selection-icon`).

---

## D11. Những gì cố tình KHÔNG lấy từ DESIGN.md / DESIGN-vercel.md

Hai file đó ([DESIGN.md](DESIGN.md), [DESIGN-vercel.md](DESIGN-vercel.md), cùng thư mục với file này) là **phân tích trang marketing bên ngoài** (Ollama, Vercel) dùng làm nguồn cảm hứng, không phải spec đã thi hành. Token trong `global.scss` đã rút gọn và đổi tên so với cả hai — khi hai bên xung đột, **file này và code thực tế thắng**:

| DESIGN*.md nói | Thực tế ở đây |
|---|---|
| `spacing.section` 88–128px giữa các band | Không có khái niệm "band" marketing. Dashboard dùng `--space-lg`/`--space-xxl` (24/32px) cho padding card. |
| `display-xl` 36–48px | Không có hero. Bậc lớn nhất đang dùng là `.card-title` 1.25rem (20px). |
| Bo góc bimodal "pill cho nút, 12–16px cho card" (Vercel) | Nút dùng `--rounded-md` (8px), không phải pill. Chỉ avatar/pulse-dot dùng `--rounded-full`. |
| Mesh gradient hero, mascot minh hoạ | Không có — đây là dashboard công cụ, không có trang chủ marketing. |
| Geist Sans/Geist Mono | Google Sans (UI) + hệ font mono mặc định OS (`--font-mono`), không nạp Geist. |

Khi thêm component mới, tra §D6/§D2 trước; chỉ mở DESIGN*.md để tham khảo *cảm giác* thiết kế (độ tương phản ink/canvas, mật độ hairline), không copy token số liệu từ đó.

---

## D12. Thêm component mới — checklist

1. Tra §D6 trước. Phần lớn UI mới ghép được từ `.card` + `.form-group`/`.form-control` + `.btn` + `CustomSelect`.
2. File `.module.scss` mới đặt theo §D9 — tuyệt đối không cạnh `.tsx`. Dùng ≥2 chỗ ⇒ file phẳng trong `assets/styles/`; riêng 1 component tự chứa ⇒ `assets/styles/<nhóm>/<TênComponent>.module.scss`.
3. Bo góc theo §D5 (`--rounded-sm/md/lg/full`), không hardcode px.
4. Mọi màu/spacing là `var(--token)`, trừ ngoại lệ ở §D2 (bề mặt luôn tối như `.log-terminal`). Cần token mới → thêm vào cả `:root` và `dark-theme-vars` trong `global.scss`.
5. Input/button/select cao 36–40px (đối chiếu `.form-control`, `.trigger`, `.btn` hiện có) — không tự chọn chiều cao khác không có lý do.
6. Không viết `style={{...}}` cho component mới, trừ giá trị tính runtime không thể biết trước lúc build CSS (xem §D10 ví dụ).
7. Trạng thái focus: viền `--accent` + `focusRing` animation (đối chiếu `.form-control:focus`) — tái dùng, không tự chế hiệu ứng focus khác.
8. Nếu class mới cần ghi đè global ⇒ dùng `:global()` như §D8.3.
9. Nếu class mới mang ngữ nghĩa state (đổi theo prop/data) ⇒ thêm ngay vào bảng §D7.
10. Trước khi sửa một file `.module.scss` có sẵn: grep xem bao nhiêu `.tsx` import nó (§D9) — nếu >1, coi là shared, cân nhắc ảnh hưởng tới tất cả consumer.
11. Chạy `npx tsc --noEmit && npx vite build`. Build phải sạch. Test cả light và dark (toggle ở góc trên bên phải).

---

## D13. Checklist review UI

- [ ] Không có hex mới trong SCSS/TSX (trừ ngoại lệ §D2); tất cả là `var(--token)`
- [ ] `grep -rn "style={{" frontend/src/` vẫn chỉ trả về 1 chỗ trong `Tooltip.tsx` (§D10)
- [ ] Bo góc dùng đúng token (§D5), không có giá trị px rời rạc
- [ ] Không có class nào bị rename (đối chiếu §D7)
- [ ] File `.module.scss` mới đặt đúng vị trí theo §D9, không co-location cạnh `.tsx`
- [ ] Không định nghĩa lại tên class global trong module, kể cả trong selector ghép (§D8.2)
- [ ] Override global dùng `:global()` (§D8.3)
- [ ] Sửa file `.module.scss` có sẵn đã grep kiểm tra hết consumer (§D9)
- [ ] Dropdown mới dùng `CustomSelect`, không tự dựng hoặc dùng `<select>` gốc
- [ ] UI nổi cần thoát scroll-clip (tooltip, popover...) tham khảo pattern portal của `Tooltip.tsx` (§D6)
- [ ] Test cả light mode và dark mode (toggle trong header)
- [ ] `npx tsc --noEmit` và `npx vite build` sạch
- [ ] Kiểm tra thủ công: connect/disconnect, chọn command, tab sidebar active, log TX/RX, field gập/mở, dropdown mở/đóng, tooltip không bị scroll cắt

---

**Lấy từ đó:**
- Pattern "mỗi thực thể là một khối độc lập có header": `.question-package` → `.field-block`
- Bấm header để gập/mở khối: `.question-setting.close` → `.field-block-header.collapsed` + `.field-block-body.collapsed`. Khác biệt: ở đây thân khối **co `max-height` bằng transition**, không unmount.
- Dropdown chọn loại đổi hẳn khối con bên dưới: `handleQuestionTypeChange` → `PayloadFieldCard.handleTypeChange`
- Đổi sang loại SELECT thì **mở sẵn một dòng option**: `PayloadFieldCard.handleTypeChange` chèn `{ name: '', value: '' }` đầu tiên
- Chặn xoá phần tử cuối cùng của danh sách bắt buộc
