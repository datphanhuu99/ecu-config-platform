# skills/frontend_ui/SKILL.md — Frontend UI Design System

Skill này quy định **cách trình bày** giao diện ECU Config Platform, dựa trên đúng những gì `frontend/src` đang triển khai (không phải bản thiết kế BMW M/motorsport cũ — đã bị bỏ hoàn toàn, xem §11).

Nó bổ sung cho `frontend/SKILL.md` (quy định kiến trúc, API client, validation, test) — hai file không chồng chéo:

| File | Trả lời câu hỏi |
|---|---|
| `frontend/SKILL.md` | Code đặt ở đâu, gọi API thế nào, validate ra sao |
| `frontend_ui/SKILL.md` (file này) | Trông như thế nào, dùng token/class nào |
| `docs/frontend-design-system.md` | Catalog chi tiết từng component (props, class, ví dụ) — file này chỉ nêu **nguyên tắc** |
| `.agents/skills/frontend_ui/DESIGN.md`, `DESIGN-vercel.md` | Tài liệu **cảm hứng** (phân tích Ollama, Vercel). Không phải spec thi hành — xem §11 |

---

## 1. Nguyên tắc nền

Hệ thống hiện tại gồm hai mode: canvas trắng (light) / gần đen (dark), chữ đen/trắng tương phản cao, thẻ phẳng viền hairline 1px, bo góc vừa phải, và đúng **một** màu accent xanh dương dùng cho focus/hover — không có màu thương hiệu thứ hai.

Bốn quy tắc bất biến:

1. **Không hardcode hex, không hardcode px rời rạc cho màu/spacing/radius.** Mọi giá trị phải là `var(--token)` khai báo trong `:root` của [frontend/src/assets/styles/global.scss](../../../frontend/src/assets/styles/global.scss). Hiện còn vài chỗ vi phạm (§9) — đó là nợ cần dọn, không phải mẫu để copy tiếp. Ngoại lệ hợp lệ duy nhất: màu bên trong `.log-terminal` (xem §2) — bề mặt đó luôn tối bất kể theme, nên **không** được dùng token đảo theo theme ở đó.
2. **Light/dark không tách file, không tách class.** Cùng một class dùng ở cả hai theme; theme chỉ đổi **giá trị** của token trong `:root[data-theme='dark']` (và `prefers-color-scheme: dark` khi người dùng chưa chọn thủ công). Không bao giờ viết `if (theme === 'dark') return <div className="dark-card">`.
3. **Card phẳng: hairline 1px + bo góc, không shadow trang trí.** Độ sâu đến từ bậc surface (`--canvas` → `--surface-soft` → `--surface-card` → `--surface-elevated`) và viền `--hairline`. Shadow chỉ dùng cho lớp nổi thật sự (dropdown, dialog, toast) — xem §5 Elevation.
4. **Một accent duy nhất.** `--accent` (xanh dương `#0070f3`) chỉ xuất hiện ở focus ring và các điểm nhấn rất hẹp. Hành động chính (`.btn-primary`) dùng `--ink` (đen/trắng đảo theo theme), không dùng accent làm nền nút.

---

## 2. Token — không bao giờ hardcode hex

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
--font-sans 'Google Sans', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif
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
| Giá trị hex, CMD code | Google Sans (kế thừa `:root`), không khai báo lại |
| Nhãn phụ, placeholder, meta | `--muted` hoặc `--body` |
| Focus ring mọi input/select | `--accent` viền + `--focus-ring` glow (animation `focusRing`) |

### Ngoại lệ có chủ đích: màu trong `.log-terminal`

`.log-terminal` (Console log ở Dashboard) luôn nền `--surface-dark` — **tối ở cả hai theme**, không đảo theo `data-theme`. Đây cũng là chỗ duy nhất trong app dùng `--font-mono`: hex dump phải thẳng cột nên không dùng Google Sans như phần còn lại. Vì vậy chữ bên trong nó **không được** dùng token đảo theo theme (`--ink`, `--body-strong`...) — ở light mode những token đó hoá đen, sẽ vô hình trên nền đen. Thay vào đó dùng hex cố định, chọn để luôn đọc được trên nền tối:

| Class | Màu | Ở đâu |
|---|---|---|
| `.log-dir.log-tx` | `#38bdf8` (xanh) | `DashboardPage.module.scss` |
| `.log-dir.log-rx` | `#10b981` (xanh lá) | `DashboardPage.module.scss` |
| `.log-data` | `#e2e8f0` | `DashboardPage.module.scss` |
| `.log-time` | `--muted` (chấp nhận được — cả hai giá trị theme đều là xám sáng trên nền đen) | `global.scss` |

**Lịch sử:** `global.scss` từng có thêm bộ `.log-tx`/`.log-rx`/`.log-error` (trắng/xám/đỏ) — đã xoá vì là code chết: `ConsoleLog.tsx` gọi `cx('log-dir', 'log-tx')` với `cx` bind vào `DashboardPage.module.scss`, module này cũng khai báo `log-tx` (bên trong selector ghép `.log-dir.log-tx`) nên CSS Modules localize luôn tên đó — bản trong `global.scss` không bao giờ được áp dụng (đúng lỗi mô tả ở §8.2). Bài học: khi thêm class mới trong module, kiểm tra tên đó có trùng với thứ đang kỳ vọng rơi về `global.scss` không.

**Nợ còn lại (không nhân rộng):** `ConnectionStatus.tsx` không còn hex rời; `DashboardPage.module.scss` chỉ còn 3 màu hex ở bảng trên (chủ đích, không phải nợ). Không có hex hardcode nào khác ngoài `.log-terminal` và variant `.btn-confirm.danger` (`color: #ffffff` cố định trên nền `--error` — cũng chủ đích, vì `--on-primary` sẽ sai theo theme ở đây).

---

## 3. Dark mode — cơ chế bắt buộc

- Theme lưu ở `localStorage['ecu-config-theme']`, áp bằng `document.documentElement.setAttribute('data-theme', 'light'|'dark')`. Hook duy nhất: [useTheme.ts](../../../frontend/src/hooks/useTheme.ts).
- [index.html](../../../frontend/index.html) có script inline set `data-theme` **trước paint đầu tiên** để tránh flash sai theme — không xoá.
- Không set `data-theme` khi người dùng chưa chọn thủ công → theo `prefers-color-scheme` của OS (xem CSS `@media` guard `:root:not([data-theme='light'])`).
- Component **không bao giờ** tự rẽ nhánh theo `theme` để đổi màu/class — chỉ token đổi. Nút toggle theme trong [App.tsx](../../../frontend/src/App.tsx) dùng class `.theme-toggle` trong `App.module.scss` (nền/viền/hover đều là token cố định, không rẽ nhánh JS) — tra đây làm mẫu khi cần một control đổi hình theo theme.

---

## 4. Typography

Font: **Google Sans** (self-host qua `@font-face` trong global.scss, weight 400/500/600/700), khai báo ở token `--font-sans`, fallback `system-ui, -apple-system, 'Segoe UI', Arial, sans-serif`. Không nạp font thứ hai cho UI. Badge hex, CMD code, giá trị kỹ thuật **cũng** dùng Google Sans, kế thừa thẳng từ `:root` — không khai báo lại `font-family` tại chỗ dùng. Chỉ `.log-terminal` được dùng `--font-mono` (xem dưới).

| Vai trò | Spec |
|---|---|
| Page/card title (`.card-title`) | 1.25rem (20px) / 500 |
| Section heading nhỏ (sidebar logo) | 1.25rem / 600 |
| Nhãn form (`.form-group label`) | 0.85rem / 500, màu `--body-strong` |
| Body / input / button | 0.85–0.9rem / 400–500 |
| Caption, meta, hint | 0.75–0.8rem / 400, màu `--muted` |
| Hex dump trong `.log-terminal` | `--font-mono`, 0.85rem — **chỗ duy nhất** dùng font mono |

Không có bậc UPPERCASE + letter-spacing bắt buộc trong hệ thống hiện tại (khác bản thiết kế BMW M cũ). Chữ hoa chỉ dùng cho giá trị nghiệp vụ thật sự là hoa (`CONNECTED`, `DISCONNECTED`, hướng log `TX`/`RX`), không dùng làm quy ước trình bày nhãn.

---

## 5. Bo góc & Elevation

| Token | Giá trị | Dùng cho |
|---|---|---|
| `--rounded-sm` | 6px | badge, chip, nút icon nhỏ |
| `--rounded-md` | 8px | input, select, button, dialog icon |
| `--rounded-lg` | 12px | card, dialog, dropdown panel, field block |
| `--rounded-full` | 9999px | avatar tròn, pulse-dot, pill trạng thái không dùng full — `.status-pill` dùng `--rounded-md` |

Elevation chỉ có 3 mức, không dùng tuỳ tiện:

1. **Flat** — card, input: viền `--hairline` 1px, không shadow.
2. **Nổi nhẹ** — dropdown options, tooltip bubble: viền + `box-shadow: 0 4px 16px rgba(0,0,0,.12)` (light) hoặc tương đương tối hơn.
3. **Modal** — `ConfirmDialog`: backdrop `rgba(0,0,0,.45)` + `box-shadow: 0 8px 32px rgba(0,0,0,.2)`, animation `dialogPop`.

Không thêm mức thứ 4. Không dùng shadow màu (glow) ngoài toast (xem §6).

---

## 6. Component chuẩn

Danh sách đầy đủ (props, variant, class) ở [docs/frontend-design-system.md](../../../docs/frontend-design-system.md). Ở đây chỉ chốt **thành phần dùng lại** — trước khi viết input/dropdown/nút mới, phải dùng component/class sau, không viết lại:

| Loại | Dùng | File |
|---|---|---|
| Text input | `<input className={cx('form-control')}>` | class global, `global.scss` |
| Textarea auto-resize | `<textarea>` + hook `useAutoResizeTextarea` | [useAutoResizeTextarea.ts](../../../frontend/src/hooks/useAutoResizeTextarea.ts) |
| Dropdown / select | `<CustomSelect>` — **không dùng `<select>` gốc, không tự dựng dropdown mới** | [CustomSelect.tsx](../../../frontend/src/components/common/CustomSelect.tsx) |
| Bộ đếm số (byte size...) | `<NumberStepper>` | [NumberStepper.tsx](../../../frontend/src/components/common/NumberStepper.tsx) |
| Hộp thoại xác nhận | `<ConfirmDialog>` | [ConfirmDialog.tsx](../../../frontend/src/components/common/ConfirmDialog.tsx) |
| Tooltip hover | `<Tooltip>` | [Tooltip.tsx](../../../frontend/src/components/common/Tooltip.tsx) |
| Toast thông báo | `react-toastify`, style ghi đè trong `global.scss` (`.Toastify__*`) | — |
| Nút | `.btn` + `.btn-primary` / `.btn-secondary` / `.btn-dashed` | `global.scss` |
| Card | `.card` + `.card-title` | `global.scss` |
| Pill trạng thái | `.status-pill` + `.status-connected`/`.status-disconnected` | `global.scss` |
| Log console | `.log-terminal` + `.log-entry` + `.log-dir.log-tx`/`.log-dir.log-rx` | `global.scss` + `DashboardPage.module.scss` (xem §2) |

`CustomSelect` khác với ghi chú cũ trong Q&A/§14 (bản trước dùng `<select>` gốc) — **đã đổi sang dropdown tự dựng** vì cần kiểm soát style trên cả hai theme và style option list. Khi thêm dropdown mới, tái dùng `CustomSelect`, không viết `<select>` gốc mới.

---

## 7. Hợp đồng bất khả xâm phạm: tên class

**Tên class mang ngữ nghĩa state là API giữa SCSS và TSX. Đổi giá trị được, đổi tên thì không** — TypeScript không báo lỗi khi class bị đổi tên mà quên sửa chỗ dùng, đây là chế độ lỗi nguy hiểm nhất của codebase này.

Danh sách class state — **không được rename**:

| Class | Sinh ra ở | Ý nghĩa |
|---|---|---|
| `.sidebar-btn.active` | [App.tsx](../../../frontend/src/App.tsx) | Tab điều hướng đang mở |
| `.inner-tab-btn.active` | [CmdConfigPage.tsx](../../../frontend/src/pages/CmdConfigPage.tsx) | Tab con đang mở |
| `.selectable-cmd.selected` | [SendingPage.tsx](../../../frontend/src/pages/SendingPage.tsx) | Command đang chọn |
| `.field-block-header.collapsed` / `.field-block-body.collapsed` | [PayloadFieldCard.tsx](../../../frontend/src/components/configure/PayloadFieldCard.tsx) | Khối payload đang gập |
| `.status-connected` / `.status-disconnected` | [ConnectionStatus.tsx](../../../frontend/src/components/parameters/ConnectionStatus.tsx) | Trạng thái cổng UART |
| `.port-row.active` | [PortList.tsx](../../../frontend/src/components/parameters/PortList.tsx) | Cổng đang được kết nối trong danh sách port |
| `.log-dir.log-tx` / `.log-dir.log-rx` | [ConsoleLog.tsx](../../../frontend/src/components/dashboard/ConsoleLog.tsx) | Hướng gói tin — **ghép chuỗi động**: `` cx('log-dir', `log-${direction.toLowerCase()}`) ``. Chỉ tồn tại trong `DashboardPage.module.scss`, xem §2 |
| `.trigger.open` / `.trigger.disabled`, `.chevron.open`, `.option.selected` | [CustomSelect.tsx](../../../frontend/src/components/common/CustomSelect.tsx) | Trạng thái dropdown mở/khoá/chọn |
| `.stepBtn:disabled` (chạm min/max) | [NumberStepper.tsx](../../../frontend/src/components/common/NumberStepper.tsx) | Giới hạn tăng/giảm |
| `.icon.danger` / `.btn-confirm.danger` | [ConfirmDialog.tsx](../../../frontend/src/components/common/ConfirmDialog.tsx) | Biến thể xác nhận nguy hiểm (xoá) |
| `.Toastify__toast--success/error/warning/info` | react-toastify, override trong `global.scss` | Loại toast — quyết định `--toast-accent` |

`.log-*` là trường hợp nặng nhất: tên class được **ghép từ dữ liệu backend** (`direction`). Backend thêm hướng mới ⇒ phải thêm rule `.log-dir.log-<hướng>` tương ứng trong `DashboardPage.module.scss` — **không** thêm vào `global.scss` (sẽ bị shadow im lặng, xem §2).

---

## 8. Cơ chế CSS Modules ở project này — đọc kỹ

Codebase dùng `classnames/bind`:

```ts
const cx = classNames.bind(styles);
```

`cx('foo')` trả về `styles['foo']` **nếu có**, ngược lại trả về đúng chuỗi `'foo'`.

Hệ quả bắt buộc phải nắm:

1. **Class global dùng được trong mọi component** dù `cx` bind vào module nào — vì không tìm thấy trong module thì nó rơi về chuỗi thô, khớp `global.scss`. Đây là lý do `cx('card')`, `cx('btn')` chạy ở mọi nơi.

2. **Trùng tên = class global bị vô hiệu, im lặng.** Nếu định nghĩa `.card` trong cả `global.scss` và một module, `cx('card')` trả về tên đã hash → chỉ rule trong module áp dụng. **Trùng tên xảy ra cả khi class chỉ xuất hiện trong một selector ghép** (`.log-dir.log-tx` vẫn khiến `log-tx` bị localize) — đây là lỗi thật đã xảy ra trong repo, xem §2. Nên: **không định nghĩa lại tên class global trong module, kể cả trong selector ghép.**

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

## 9. Zero inline style — mục tiêu, chưa đạt

`grep -rl "style={{" frontend/src/` hiện trả về **4 file** (`PayloadFieldCard.tsx`, `ReceivingCommandConfig.tsx`, `SendingCommandConfig.tsx`, `SendingPage.tsx`, ~37 chỗ) — giảm so với trước (từng là 6 file/~50 chỗ; header `App.tsx` đã chuyển hết sang `App.module.scss`, xem §3). Đây vẫn là **nợ hiện tại**, không phải quy tắc đang giữ được — nhưng vẫn là quy tắc cần tuân thủ cho code **mới**:

- Code mới không thêm `style={{...}}` — chuyển thành class trong module SCSS tương ứng.
- Khi sửa một file đã có inline style vì lý do khác, tiện thì dọn luôn đoạn đang chạm tới; không bắt buộc dọn sạch cả file trong cùng một PR không liên quan.
- Ngoại lệ hợp lệ: `PayloadFieldCard.tsx` dùng `style={{ borderColor, boxShadow }}` để phản ánh trạng thái kéo-thả (`isDragging`/`isDragOver`) tính toán runtime theo từng item — có thể chuyển sang CSS class bằng data-attribute (`data-drag-over`) thay vì giữ nguyên, nhưng không phải ưu tiên.

Icon lucide nhận `className`, không nhận màu qua prop `color`.

---

## 10. Domain utils dùng lại — đừng viết lại logic đã có

Ba việc hay bị chép tay lại thay vì import — kiểm tra trước khi viết:

| Cần làm | Dùng | File |
|---|---|---|
| Format CMD code / số thành hex có padding (`0x1A`) | `toHexString(num, padding)` | [hexUtils.ts](../../../frontend/src/utils/hexUtils.ts) — **không** tự viết `.toString(16).toUpperCase().padStart(n, '0')` |
| Giá trị lớn nhất cho N byte | `maxValueForSize(sizeBytes)` | [hexUtils.ts](../../../frontend/src/utils/hexUtils.ts) — dùng ở cả form tạo field lẫn màn hình Send, phải cùng một hàm |
| Lấy message lỗi từ backend trong `catch` | `getErrorMessage(err, fallback)` | [errorUtils.ts](../../../frontend/src/utils/errorUtils.ts) — đọc `err.response.data.detail` nếu là Axios error, không thì trả `fallback` |
| Dựng frame UART (CMD + LEN + DATA + CRC16) từ command + override | `buildTxFrame(cmd, overrides)` | [frameBuilder.ts](../../../frontend/src/utils/frameBuilder.ts) — hàm thuần, trả `{ ok: true, frame }` hoặc `{ ok: false, error }`, không tự inline lại phép tính CRC/hex trong component |
| Lấy danh sách TX command từ backend | hook `useCommands()` | [useCommands.ts](../../../frontend/src/hooks/useCommands.ts) — mọi màn cần danh sách command đều gọi hook này, không tự viết `fetchCommands` cục bộ |

Lý do tách riêng: các phép tính này (max value theo size, format hex, dựng frame) từng bị cài lại độc lập ở `PayloadFieldCard.tsx` và `SendingPage.tsx` với công thức viết tay giống hệt nhau — hai bản độc lập rất dễ lệch nhau khi một bên được sửa mà bên kia quên theo (đúng kiểu "nhập nhằng" cần tránh). `buildTxFrame` còn tách logic dựng frame (thuần, test được) ra khỏi component UI (`SendingPage.tsx`) — trước đó phép tính CRC/hex nằm thẳng trong handler `onClick`, không cách nào unit-test độc lập với React.

---

## 11. Những gì cố tình KHÔNG lấy từ DESIGN.md / DESIGN-vercel.md

Hai file đó là **phân tích trang marketing bên ngoài** (Ollama, Vercel) dùng làm nguồn cảm hứng, không phải spec đã thi hành. Token trong `global.scss` đã rút gọn và đổi tên so với cả hai — khi hai bên xung đột, **file này và code thực tế thắng**:

| DESIGN*.md nói | Thực tế ở đây |
|---|---|
| `spacing.section` 88–128px giữa các band | Không có khái niệm "band" marketing. Dashboard dùng `--space-lg`/`--space-xxl` (24/32px) cho padding card. |
| `display-xl` 36–48px | Không có hero. Bậc lớn nhất đang dùng là `.card-title` 1.25rem (20px). |
| Bo góc bimodal "pill cho nút, 12–16px cho card" (Vercel) | Nút dùng `--rounded-md` (8px), không phải pill. Chỉ avatar/pulse-dot dùng `--rounded-full`. |
| Mesh gradient hero, mascot minh hoạ | Không có — đây là dashboard công cụ, không có trang chủ marketing. |
| Geist Sans/Geist Mono | Google Sans cho toàn UI (`--font-sans`) + `--font-mono` riêng cho `.log-terminal`, không nạp Geist. |

Khi thêm component mới, tra §6/§2 trước; chỉ mở DESIGN*.md để tham khảo *cảm giác* thiết kế (độ tương phản ink/canvas, mật độ hairline), không copy token số liệu từ đó.

---

## 12. Thêm component mới — checklist

1. Tra §6 và §10 trước. Phần lớn UI mới ghép được từ `.card` + `.form-group`/`.form-control` + `.btn` + `CustomSelect`, và phần lớn phép tính domain đã có sẵn ở `utils/`.
2. Class mới đặt ở đâu: dùng ≥2 trang ⇒ `global.scss`; riêng một trang/khối ⇒ module của trang/khối đó.
3. Bo góc theo §5 (`--rounded-sm/md/lg/full`), không hardcode px.
4. Mọi màu/spacing là `var(--token)`, trừ ngoại lệ ở §2 (bề mặt luôn tối như `.log-terminal`). Cần token mới → thêm vào cả `:root` và `dark-theme-vars` trong `global.scss`.
5. Input/button/select cao 36–40px (đối chiếu `.form-control`, `.trigger`, `.btn` hiện có) — không tự chọn chiều cao khác không có lý do.
6. Không viết `style={{...}}` cho component mới (xem §9).
7. Trạng thái focus: viền `--accent` + `focusRing` animation (đối chiếu `.form-control:focus`) — tái dùng, không tự chế hiệu ứng focus khác.
8. Nếu class mới cần ghi đè global ⇒ dùng `:global()` như §8.3.
9. Nếu class mới mang ngữ nghĩa state (đổi theo prop/data) ⇒ thêm ngay vào bảng §7.
10. Chạy `npx tsc --noEmit && npx vite build`. Build phải sạch. Test cả light và dark (toggle ở góc trên bên phải).

---

## 13. Checklist review UI

- [ ] Không có hex mới trong SCSS/TSX (trừ ngoại lệ §2); tất cả là `var(--token)`
- [ ] Không thêm `style={{...}}` mới (§9)
- [ ] Bo góc dùng đúng token (§5), không có giá trị px rời rạc
- [ ] Không có class nào bị rename (đối chiếu §7)
- [ ] Không định nghĩa lại tên class global trong module, kể cả trong selector ghép (§8.2)
- [ ] Override global dùng `:global()` (§8.3)
- [ ] Không khai báo lại `font-family` trong module (toàn app kế thừa `--font-sans`); `--font-mono` chỉ được xuất hiện ở `.log-terminal`; format hex dùng `toHexString` (§10)
- [ ] Dropdown mới dùng `CustomSelect`, không tự dựng hoặc dùng `<select>` gốc
- [ ] Test cả light mode và dark mode (toggle trong header)
- [ ] `npx tsc --noEmit` và `npx vite build` sạch
- [ ] Kiểm tra thủ công: connect/disconnect, chọn command, tab active, log TX/RX, field gập/mở, dropdown mở/đóng

---

## 14. Về folder `Q&A/` — dùng làm gì và KHÔNG dùng làm gì

[Q&A/](../../../Q&A/) là một app vanilla HTML/CSS/JS riêng, được đưa vào repo làm **tài liệu tham khảo về cấu trúc tương tác**, không phải về thẩm mỹ.

**Lấy từ đó:**
- Pattern "mỗi thực thể là một khối độc lập có header": `.question-package` → `.field-block`
- Bấm header để gập/mở khối: `.question-setting.close` → `.field-block-header.collapsed` + `.field-block-body.collapsed`. Khác biệt: ở đây thân khối **co `max-height` bằng transition**, không unmount.
- Dropdown chọn loại đổi hẳn khối con bên dưới: `handleQuestionTypeChange` → `PayloadFieldCard.handleTypeChange`
- Đổi sang loại SELECT thì **mở sẵn một dòng option**: `PayloadFieldCard.handleTypeChange` chèn `{ name: '', value: '' }` đầu tiên
- Chặn xoá phần tử cuối cùng của danh sách bắt buộc

**Không lấy:**

| Q&A dùng | Ở đây |
|---|---|
| Pastel green, soft shadow, fade-in nặng | Hairline + flat, xem §5. |
| `innerHTML` + query DOM để đọc state | React controlled component. State là nguồn duy nhất. |
| Vanilla JS, không framework | Vite + React + TS. |

`Q&A/CLAUDE.md` là file hướng dẫn của **app đó**. Nó không điều chỉnh công việc trên `frontend/`.
