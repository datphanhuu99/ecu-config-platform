# Frontend Design System — ECU Config Platform

Tài liệu này mô tả **đúng những gì đang chạy** trong `frontend/src`: token, typography, và spec chi tiết từng component chuẩn. Đây là catalog tra cứu — quy tắc bắt buộc và checklist review nằm ở [.agents/skills/frontend_ui/SKILL.md](../.agents/skills/frontend_ui/SKILL.md), không lặp lại ở đây.

Nguồn sự thật duy nhất cho token: [frontend/src/assets/styles/global.scss](../frontend/src/assets/styles/global.scss).

---

## 1. Triết lý thiết kế

Hệ thống lấy cảm hứng từ Vercel/Geist: canvas trắng (light) / gần đen (dark), một tông "ink" đen-trắng đảo theo theme carry toàn bộ heading/text/nút chính, thẻ phẳng viền hairline 1px, bo góc vừa (8–12px), và **một** accent xanh dương (`#0070f3`) chỉ dùng cho focus ring. Không gradient trang trí, không glassmorphism (trừ toast — xem §8.6), không màu thương hiệu thứ hai.

Đây là dashboard công cụ kỹ thuật (cấu hình lệnh UART/ECU), không phải trang marketing — mật độ thông tin cao, ưu tiên đọc nhanh hex/CMD code hơn là trình bày hoa mỹ.

---

## 2. Design tokens

### 2.1 Màu — Light / Dark

Khai báo trong `:root` (light) và mixin `dark-theme-vars`, áp bằng `[data-theme='dark']` hoặc `prefers-color-scheme: dark` khi chưa chọn thủ công.

| Token | Light | Dark | Dùng cho |
|---|---|---|---|
| `--canvas` | `#ffffff` | `#0a0a0a` | Nền trang, nền input |
| `--surface-soft` | `#fafafa` | `#171717` | Nền phụ (hover row, khối option, sidebar-btn hover) |
| `--surface-card` | `#ffffff` | `#0a0a0a` | Nền dialog, toast |
| `--surface-elevated` | `#fafafa` | `#262626` | Hover trên surface-soft (step button hover) |
| `--surface-dark` | `#000000` | `#171717` | Log terminal (luôn tối kể cả ở light mode) |
| `--sidebar-bg` | `#ffffff` | `#151515` | Nền sidebar |
| `--ink` | `#000000` | `#ffffff` | Heading, nút primary (nền), giá trị chính |
| `--on-primary` | `#ffffff` | `#000000` | Chữ trên nền `--ink` |
| `--ink-deep` | `#171717` | `#f2f2f2` | Hover của nút primary |
| `--body-strong` | `#444444` | `#e5e5e5` | Nhãn form, text nhấn mạnh vừa |
| `--body` | `#666666` | `#a3a3a3` | Body text mặc định |
| `--muted` | `#999999` | `#737373` | Placeholder, caption, meta |
| `--hairline` | `#eaeaea` | `#2e2e2e` | Viền card/input mặc định |
| `--hairline-strong` | `#d9d9d9` | `#404040` | Viền nút secondary, hover state |
| `--accent` | `#0070f3` | `#0070f3` | Focus border |
| `--focus-ring` | `rgba(0,112,243,.2)` | `rgba(148,163,184,.2)` | Glow quanh focus (animation `focusRing`) |
| `--success` | `#10b981` | `#22c55e` | Kết nối, DATA hợp lệ |
| `--error` | `#ee0000` | `#f87171` | Lỗi, xoá, disconnect |
| `--warning` | `#f5a623` | `#fbbf24` | Cảnh báo, override lệch default |

### 2.2 Bo góc

| Token | Giá trị |
|---|---|
| `--rounded-none` | 0px |
| `--rounded-sm` | 6px |
| `--rounded-md` | 8px |
| `--rounded-lg` | 12px |
| `--rounded-full` | 9999px |

### 2.3 Spacing

`--space-xs` 8px · `--space-sm` 12px · `--space-md` 16px · `--space-lg` 24px · `--space-xxl` 32px. Nhiều nơi trong module SCSS vẫn dùng `rem` rời rạc (`0.75rem`, `1.25rem`...) thay vì token — chấp nhận được cho spacing cục bộ trong một component, nhưng padding/gap lặp lại ở ≥2 nơi nên nâng thành token.

### 2.4 Typography

Font chính: **Google Sans** (self-host, 4 weight 400/500/600/700), fallback `system-ui, -apple-system, 'Segoe UI', Arial, sans-serif`. Font mono: `--font-mono` = `ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace`.

| Vai trò | Size / Weight | Nơi dùng |
|---|---|---|
| Card title | 1.25rem / 500 | `.card-title` |
| Logo/brand heading | 1.25rem / 600 | `.logo-section h1` |
| Selected command title | 1rem / 600 | tiêu đề trong `SendingPage` |
| Nhãn form | 0.85rem / 500, màu `--body-strong` | `.form-group label` |
| Input/select/button text | 0.85–0.9rem / 400–500 | `.form-control`, `.btn`, `CustomSelect` |
| Caption/meta/hint | 0.75–0.8rem / 400, màu `--muted` | badge, log time, empty state |
| Log/hex/CMD code | 0.85rem, `--font-mono` | `.log-terminal`, `.badge-hex`, `.cmd-hex` |

Không có quy ước UPPERCASE bắt buộc cho nhãn. Chữ hoa chỉ dùng khi giá trị nghiệp vụ vốn là hoa (`CONNECTED`, `TX`, `RX`).

### 2.5 Elevation (3 mức, không thêm mức mới)

| Mức | CSS | Dùng cho |
|---|---|---|
| Flat | viền `--hairline` 1px, không shadow | Card, input, field block |
| Nổi nhẹ | viền + `box-shadow: 0 4px 16px rgba(0,0,0,.12)` | Dropdown options (`CustomSelect`), tooltip bubble |
| Modal | backdrop `rgba(0,0,0,.45)` + `box-shadow: 0 8px 32px rgba(0,0,0,.2)` | `ConfirmDialog` |

---

## 3. Dark mode

- Hook: [useTheme.ts](../frontend/src/hooks/useTheme.ts) — `theme: 'light'|'dark'`, `toggleTheme()`. Lưu `localStorage['ecu-config-theme']`, set attribute `data-theme` trên `<html>`.
- [index.html](../frontend/index.html) chạy script inline trước paint để áp theme đã lưu, tránh flash sai màu (FOUC theme).
- Không đặt theo `prefers-color-scheme` khi người dùng đã chọn thủ công — `:root:not([data-theme='light'])` guard trong `global.scss`.
- **Component không rẽ nhánh JS theo `theme`** để đổi màu — chỉ token đổi. Nút toggle theme (`.theme-toggle` trong `App.module.scss`) là mẫu chuẩn: nền/viền/hover đều token cố định, không có `theme === 'dark' ? ... : ...` trong JSX.
- Toggle nằm ở góc phải header (`App.tsx`), icon `Sun`/`Moon` từ `lucide-react`.

---

## 4. Component chuẩn

### 4.1 Button

Class: `.btn` (base bắt buộc) + 1 trong 3 biến thể. Khai báo trong `global.scss`.

| Biến thể | Nền | Viền | Chữ | Dùng cho |
|---|---|---|---|---|
| `.btn-primary` | `--ink` | `--ink` | `--on-primary` | Hành động chính: Save, Connect, Send |
| `.btn-secondary` | `--canvas` | `--hairline-strong` | `--ink` | Hành động phụ: Cancel, Edit |
| `.btn-dashed` | trong suốt | dashed `--hairline-strong` | `--body` | Hành động "Add" (Add Option, Add Field) |

Kích thước cố định: `height: 36px`, `padding: 0.5rem 1.25rem`, `border-radius: var(--rounded-md)`, `font-size: 0.85rem / 500`. Hover: `.btn-primary` → nền `--ink-deep`; `.btn-secondary` → nền `--surface-soft`; `.btn-dashed` → viền/chữ `--ink` + nền `--surface-soft`. Disabled: nền `--surface-soft`, chữ `--muted`, `cursor: not-allowed`.

Biến thể theo domain (định nghĩa trong module riêng, luôn nâng specificity bằng `:global(.btn)`): `.btn-delete` (chữ `--error`), `.btn-disconnect` (chữ `--error`), `.btn-icon`/`.btn-icon-sm` (nút vuông chỉ icon).

```tsx
<button className={cx('btn', 'btn-primary')} onClick={handleSave}>Save</button>
```

### 4.2 Text input

Class global `.form-control`, không cần component riêng.

```tsx
<div className={cx('form-group')}>
  <label>Name</label>
  <input type="text" className={cx('form-control')} placeholder="Speed" value={v} onChange={...} />
</div>
```

Spec: `height: 40px`, `padding: 0.55rem 1rem`, viền `--hairline`, `border-radius: var(--rounded-md)`, nền `--canvas`. Focus: viền chuyển `--accent` + animation `focusRing` (glow lan ra 3px trong 0.25s). Placeholder màu `--muted`.

`.form-group` là wrapper bắt buộc khi có `<label>` — tự thêm `margin-bottom: 1.25rem` và style cho `label` con.

### 4.3 Textarea auto-resize

Không có class riêng — dùng `.form-control` + hook [useAutoResizeTextarea.ts](../frontend/src/hooks/useAutoResizeTextarea.ts) để tự giãn chiều cao theo nội dung (dùng cho ô Description nhiều dòng trong `SendingCommandConfig`).

```tsx
const ref = useAutoResizeTextarea(description);
<textarea ref={ref} className={cx('form-control')} style={{ resize: 'none', minHeight: '60px', overflow: 'hidden' }} value={description} onChange={...} />
```

`textarea.form-control` trong `global.scss` tự đổi `border-radius` sang `--rounded-lg` và bỏ `height: 40px` cố định.

### 4.4 Dropdown — `CustomSelect`

**Component chuẩn duy nhất cho chọn 1-trong-nhiều.** Không dùng `<select>` gốc, không tự dựng dropdown khác.

File: [CustomSelect.tsx](../frontend/src/components/common/CustomSelect.tsx) + `.module.scss` cùng thư mục.

```tsx
<CustomSelect
  value={field.type}
  onChange={v => handleTypeChange(v as PayloadType)}
  options={[{ label: 'INPUT', value: 'INPUT' }, { label: 'SELECT', value: 'SELECT' }]}
  placeholder="Select..."   // optional, default 'Select...'
  disabled={false}           // optional
/>
```

Hành vi:
- Click ra ngoài (`mousedown` trên `document`) tự đóng — xử lý qua `useRef` + `useEffect`.
- `disabled` tự đóng dropdown nếu đang mở.
- Danh sách rỗng hiện `<li>No options</li>` (class `.empty`).
- Option đang chọn có class `.selected` (nền `--ink`, chữ `--on-primary`).
- Mở/đóng bằng đổi **icon** `ChevronDown` xoay 180° qua CSS (`transform: rotate`), không đổi icon component.
- Panel option: `position: absolute`, `max-height: 220px`, `overflow-y: auto`, animation `dropdownSlide` (trượt xuống + fade), shadow nổi nhẹ (§2.5).

Trigger cùng chiều cao/viền/radius với `.form-control` (40px, `--rounded-md`) để đứng cạnh input trong cùng một `.form-row` mà không lệch.

### 4.5 Number stepper

Dùng cho giá trị số nguyên có nút tăng/giảm (ví dụ: byte size của payload field). File: [NumberStepper.tsx](../frontend/src/components/common/NumberStepper.tsx).

```tsx
<NumberStepper value={field.size} onChange={v => onChange({ size: v })} min={1} max={8} />
```

- `value`/`onChange` là **string** (không phải number) — component tự lọc non-digit (`replace(/[^0-9]/g, '')`) và tự clamp theo `min`/`max` khi bấm nút.
- Nút `-`/`+` tự disable khi chạm `min`/`max` (`atMin`/`atMax`).
- Input giữa cho phép gõ tay, không tự clamp khi gõ (chỉ lọc ký tự) — clamp chỉ áp khi bấm nút tăng/giảm.
- Khung ngoài `height: 40px` khớp `.form-control`/`CustomSelect` trigger.

### 4.6 Confirm dialog

Dùng cho mọi hành động phá huỷ (xoá command, xoá field). **Không dùng `window.confirm`.** File: [ConfirmDialog.tsx](../frontend/src/components/common/ConfirmDialog.tsx).

```tsx
<ConfirmDialog
  open={pendingDeleteId !== null}
  title="Delete command?"
  message="This action cannot be undone."
  danger
  confirmLabel="Delete"
  onConfirm={handleConfirmDelete}
  onCancel={() => setPendingDeleteId(null)}
/>
```

- `danger` đổi icon-badge và nút confirm sang `--error`.
- Đóng bằng phím `Escape` (listener gắn khi `open === true`).
- Click backdrop đóng dialog; click trong `.dialog` không nổi bọt (`e.stopPropagation()`).
- Nút confirm có `autoFocus`.

### 4.7 Tooltip

Hiện chú thích khi hover/focus vào phần tử con. File: [Tooltip.tsx](../frontend/src/components/common/Tooltip.tsx).

```tsx
<Tooltip content="Byte thứ tự trong DATA, tính từ 0">
  <Info size={14} />
</Tooltip>
```

- Bubble xuất hiện phía trên, căn giữa theo chiều ngang, nền `--ink` / chữ `--on-primary` (đảo màu so với nền trang — luôn tương phản cao bất kể theme).
- Trigger bằng cả `:hover`, `:focus-visible`, `:focus-within` — hỗ trợ bàn phím, không chỉ chuột.
- `content` là `string` đơn giản, không nhận JSX — giữ tooltip ngắn.

### 4.8 Toast (react-toastify)

Không có wrapper component riêng — style override toàn cục trong `global.scss` (`.Toastify__*`), theo theme tự động vì dùng token thay vì hex cứng.

- 4 loại: `success`/`error`/`warning`/`info`, mỗi loại có `--toast-accent` riêng (mượn từ `--success`/`--error`/`--warning`/`--accent`) → viền + glow + vạch dọc trái 2px cùng màu.
- Nền toast = `--surface-card` (đổi theo theme), không hardcode nền tối cố định.
- Icon mặc định của thư viện bị ẩn (`display: none`), progress bar giữ animation nhưng ẩn bằng `opacity: 0` (không dùng `display: none` — sẽ làm hỏng auto-close vì animation không chạy).

```ts
import { toast } from 'react-toastify';
toast.success('Command saved');
toast.error('Failed to connect');
```

### 4.9 Card

```tsx
<div className={cx('card')}>
  <h2 className={cx('card-title')}><Activity size={20} /> Connection Status</h2>
  {/* nội dung */}
</div>
```

`.card`: nền `--surface-card`, viền `--hairline` 1px, `border-radius: var(--rounded-lg)`, `padding: 2rem`. `.card-title` luôn đi kèm icon `lucide-react` bên trái + text, `gap: 0.5rem`.

### 4.10 Status pill

```tsx
<div className={cx('status-pill', status?.connected ? 'status-connected' : 'status-disconnected')}>
  <div className={cx('pulse-dot')}></div>
  {status?.connected ? 'CONNECTED' : 'DISCONNECTED'}
</div>
```

`.pulse-dot` là chấm tròn 8px, `background: currentColor`, animation `pulse` (nhấp nháy opacity 2s infinite) — kế thừa màu từ `.status-connected` (`--success`) hoặc `.status-disconnected` (`--error`).

### 4.11 Bảng dữ liệu

```tsx
<div className={cx('table-container')}>
  <table className={cx('custom-table')}>...</table>
</div>
```

`.table-container` bọc ngoài để scroll ngang + bo góc; `.custom-table` chính là bảng, header nền `--surface-soft`, hover row nền `--surface-soft`.

### 4.12 Log console

```tsx
<div className={cx('log-terminal')}>
  {logs.map(log => (
    <div className={cx('log-entry')}>
      <span className={cx('log-time')}>[{time}]</span>
      <span className={cx('log-dir', `log-${log.direction.toLowerCase()}`)}>{log.direction}</span>
      <span className={cx('log-data')}>{log.raw_bytes}</span>
    </div>
  ))}
</div>
```

`.log-terminal` luôn nền `--surface-dark` (đen ở cả hai theme — đây là màn hình "terminal" mô phỏng, không theo canvas). Vì bề mặt này không đảo theo theme, màu chữ bên trong (`.log-dir.log-tx` xanh `#38bdf8`, `.log-dir.log-rx` xanh lá `#10b981`, `.log-data` `#e2e8f0`) là **hex cố định có chủ đích**, không phải nợ cần tokenize — đổi sang token đảo theme (`--ink`...) sẽ làm chữ biến mất ở light mode. Chi tiết + lịch sử một bug class-shadow đã sửa ở đây: xem SKILL.md §2. Class hướng được **ghép chuỗi động từ dữ liệu backend** (`log-${direction}`) và chỉ được định nghĩa trong `DashboardPage.module.scss` — hướng mới từ backend cần thêm rule ở đúng file đó, không thêm vào `global.scss`.

### 4.13 Badge

`.badge-hex` (nền `--surface-soft`, `--font-mono`, viền `--hairline`) cho giá trị hex; `.badge-info` (không viền) cho thông tin phụ.

### 4.14 Sidebar navigation

```tsx
<button className={cx('sidebar-btn', { active: activeTab === 'dashboard' })}>
  <Activity size={18} /> Dashboard
</button>
```

`.sidebar-btn`: nền trong suốt, chữ `--body`; hover → chữ `--ink` + nền `--surface-soft`; `.active` → nền `--ink`, chữ `--on-primary` (đảo hoàn toàn, không chỉ đổi viền).

### 4.15 Tab con (inner tabs)

Dùng trong `CmdConfigPage` để chuyển TX/RX Command. `.inner-tab-btn.active` không đổi nền — chỉ đổi màu chữ sang `--ink` và vẽ underline 2px bằng `::after` với animation `tabUnderline` (scale-x từ trái sang).

### 4.16 Payload field card (khối cấu hình field)

Component phức hợp nhất trong hệ thống — mỗi payload field render thành **một khối độc lập, gập/mở được**, theo pattern "question package" tham khảo từ `Q&A/` (xem SKILL.md §14).

File: [PayloadFieldCard.tsx](../frontend/src/components/configure/PayloadFieldCard.tsx) + [PayloadOptionRow.tsx](../frontend/src/components/configure/PayloadOptionRow.tsx), style trong `CmdConfigPage.module.scss`.

Cấu trúc:
- `.field-block` — khung ngoài, viền `--hairline`, `--rounded-lg`, hỗ trợ kéo-thả sắp xếp lại (`draggable` trên `.field-drag-handle`, `onDragOver`/`onDrop` trên khối).
- `.field-block-header` — click để gập/mở (`setCollapsed`), chứa: drag handle, `.field-index-badge` (số thứ tự — **là thứ tự byte thật trong DATA**, không phải trang trí), tiêu đề, chevron, nút xoá.
- `.field-block-body` — co giãn bằng `max-height` + `opacity` transition khi `.collapsed` (không unmount — khác Q&A gốc).
- Bên trong: `form-row` 3 cột (Name / Size qua `NumberStepper` / Type qua `CustomSelect`) → Description → nhánh theo `type`:
  - `type === 'SELECT'`: `.option-list` (viền trái `--hairline` để phân cấp) chứa các `PayloadOptionRow` + nút `.btn-dashed` "Add Option". Khi vừa chuyển sang SELECT, tự chèn sẵn 1 option rỗng — không để danh sách trống.
  - `type === 'INPUT'`: một input giá trị mặc định (decimal), giới hạn hiển thị `0-{maxValueForSize(size)}` tính từ số byte.

Kéo-thả dùng inline style cho `opacity`/`borderColor`/`boxShadow` runtime (`isDragging`/`isDragOver`) — đây là ngoại lệ được chấp nhận cho §9 "Zero inline style" trong SKILL.md vì giá trị phụ thuộc state kéo-thả tức thời của từng item, không phải style tĩnh.

---

## 5. Domain utils dùng lại

Trước khi tự viết phép tính hex/frame/lỗi trong component, kiểm tra `utils/` — các hàm này từng bị chép tay lặp lại ở nhiều nơi với công thức hơi khác nhau, đã gộp về một chỗ:

| Hàm | File | Việc |
|---|---|---|
| `toHexString(num, padding)` | [hexUtils.ts](../frontend/src/utils/hexUtils.ts) | Số → chuỗi hex hoa, pad 0 bên trái. Dùng cho mọi chỗ hiện CMD ID/hex (`0x1A`) — thay cho tự viết `.toString(16).toUpperCase().padStart(n, '0')`. |
| `maxValueForSize(sizeBytes)` | [hexUtils.ts](../frontend/src/utils/hexUtils.ts) | `2^(8·size) - 1`. Dùng ở cả form tạo payload field (`PayloadFieldCard`) lẫn màn hình Send (`SendingPage`) — một nguồn duy nhất để hai nơi luôn khớp giới hạn giá trị. |
| `calculateCrc16(dataHex)` | [hexUtils.ts](../frontend/src/utils/hexUtils.ts) | CRC16/MODBUS trên chuỗi hex, dùng trong `buildTxFrame`. |
| `getErrorMessage(err, fallback)` | [errorUtils.ts](../frontend/src/utils/errorUtils.ts) | Lấy `err.response.data.detail` nếu là lỗi Axios có detail dạng string, ngược lại trả `fallback`. Dùng trong mọi `catch` gọi API để hiện đúng lỗi backend thay vì text chung chung. |
| `buildTxFrame(cmd, overrides)` | [frameBuilder.ts](../frontend/src/utils/frameBuilder.ts) | Hàm thuần dựng frame UART (`CMD + LEN + DATA + CRC16`) từ `TxCommandWithPayloads` + map override giá trị từng field. Trả `{ ok: true, frame }` hoặc `{ ok: false, error }` — không throw, không gọi toast bên trong (side effect UI ở nơi gọi). |
| Hook `useCommands()` | [useCommands.ts](../frontend/src/hooks/useCommands.ts) | `{ commands, fetchCommands }` — nguồn danh sách TX command duy nhất; `SendingPage` và `SendingCommandConfig` cùng dùng, không tự fetch riêng. |

Ví dụ trước/sau ở `SendingPage.tsx` — logic dựng frame từng nằm thẳng trong handler `onClick`, không test được độc lập với React:

```ts
// Trước — tính tay trong component, trùng công thức max-value với PayloadFieldCard
const maxVal = Math.pow(2, p.size * 8) - 1;
...
const frame = body + toHexString(crc, 4);
toast.info(...);

// Sau — logic thuần tách riêng, component chỉ gọi và hiển thị kết quả
const result = buildTxFrame(selectedCmd, overrides);
if (!result.ok) { toast.error(result.error); return; }
toast.info(`TX → ${result.frame...}`);
```

---

## 6. Layout khung ngoài

- `.app-layout`: flex hàng ngang, `sidebar` (260px cố định) + `.main-content` (flex: 1, scroll dọc, `animation: fadeIn`).
- `.sidebar`: nền `--sidebar-bg`, bo `--rounded-lg`, shadow nhẹ cố định `0 4px 12px rgba(0,0,0,.12)` (elevation ngoại lệ — sidebar luôn "nổi" so với canvas dù ở theme nào).
- `.dashboard-grid`: 2 cột `1.2fr 0.8fr`, sập về 1 cột dưới `1024px`.
- Nhiều trang (`SendingPage`, `CmdConfigPage`) dùng pattern "card cột cố định chiều cao, chỉ list bên trong scroll" — xem comment trong `SendingPage.module.scss`/`CmdConfigPage.module.scss` (`min-height: 0` trên card, `flex: 1; overflow-y: auto` trên list con).

---

## 7. Nợ kỹ thuật đã biết (không nhân rộng khi viết code mới)

| Vấn đề | Vị trí | Ghi chú |
|---|---|---|
| ~38 chỗ `style={{...}}` | `PayloadFieldCard.tsx` (3, hợp lệ — xem §4.16), `ReceivingCommandConfig.tsx` (1), `SendingCommandConfig.tsx` (20), `ParametersPage.tsx` (1), `SendingPage.tsx` (13) | `App.tsx` đã dọn sạch (chuyển hết sang `App.module.scss`) — không còn trong danh sách. Còn lại là các trang/form phức tạp chưa có class SCSS tương ứng cho từng khối layout. |
| Hex hardcode ngoài token | `.log-terminal` (`.log-dir.log-tx`/`.log-dir.log-rx`/`.log-data` trong `DashboardPage.module.scss`), `.btn-confirm.danger` (`ConfirmDialog.module.scss`) | **Không phải nợ** — chủ đích, xem §2.1 exception và §4.12. Đừng "sửa" các chỗ này thành token đảo theme. |

**Đã dọn (trước đây từng nằm trong bảng này):** `#94a3b8`/`#ef4444` trong `DashboardPage.module.scss` → `--muted`/`--error`; `#94a3b8` trong `ReceivingCommandConfig.tsx` → `--muted`; toggle theme trong `App.tsx` → `.theme-toggle` token-hoá hoàn toàn (§3); `maxValueForSize`/format hex/frame-building từng bị chép tay lặp lại → gộp về `utils/` (§5); `SendingPage.tsx` từng tự fetch command riêng thay vì dùng `useCommands()` → đã dùng chung hook.

Xem SKILL.md §9 và §2 để biết mức độ bắt buộc dọn khi chạm vào các file còn nợ.

---

## 8. Thêm component mới

Tra §4 và §5 trước — phần lớn nhu cầu ghép được từ `.card` + `.form-group`/`.form-control` + `.btn` + `CustomSelect`, và phần lớn phép tính domain đã có sẵn trong `utils/`. Checklist đầy đủ và quy tắc bắt buộc nằm ở [SKILL.md §12–13](../.agents/skills/frontend_ui/SKILL.md#12-thêm-component-mới--checklist).
