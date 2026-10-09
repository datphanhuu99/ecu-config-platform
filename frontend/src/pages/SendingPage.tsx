import React, { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { toast } from 'react-toastify';
import { commandApi } from '../api/commandApi';
import { ecuApi } from '../api/ecuApi';
import { useCommands } from '../hooks/useCommands';
import { useEcuConnectionContext } from '../contexts/EcuConnectionContext';
import { useLogStreamContext } from '../contexts/LogStreamContext';
import { TxCommand, TxCommandWithPayloads } from '../types';
import { Send, MousePointerClick, Zap, Search, Info, Terminal } from 'lucide-react';
import { CustomSelect } from '../components/common/CustomSelect';
import { LogTerminal } from '../components/common/LogTerminal';
import { Tooltip } from '../components/common/Tooltip';
import { maxValueForSize, toHexString } from '../utils/hexUtils';
import { buildTxFrame } from '../utils/frameBuilder';
import { getErrorMessage } from '../utils/errorUtils';
import classNames from 'classnames/bind';
import styles from '../assets/styles/SendingPage.module.scss';

const cx = classNames.bind(styles);

/* Dock console log — chiều cao do người dùng kéo.
   Trần tính theo chiều cao thực của grid, trừ đi row-gap và chỗ tối thiểu
   phải chừa cho khung Execute bên dưới. Thiếu một trong hai số trừ đó là
   grid vượt quá 100% chiều cao: trang sinh thanh cuộn, và khung Execute bị
   bóp nhỏ hơn nội dung nên nút Send tràn ra ngoài thẻ. */
const DOCK_DEFAULT_HEIGHT = 260;
const DOCK_MIN_HEIGHT = 120;
/* Phần "khung" của thẻ Execute: padding thẻ + tiêu đề + tóm tắt lệnh +
   nút Send — tất cả trừ danh sách payload. Chỉ là giá trị dự phòng; bình
   thường con số này được đo từ DOM (xem measureExecuteChrome). */
const EXECUTE_CHROME_FALLBACK = 300;

/* Kéo hết cỡ thì hàng Execute không về hẳn 0 mà còn 2px — vừa đúng viền
   trên + viền dưới của .card, nên thẻ vẫn hiện thành một đường kẻ thay vì
   biến mất. Về 0 thì border-box cũng bằng 0 và không vẽ gì cả. */
const EXECUTE_COLLAPSED_HEIGHT = 2;

/* Cột Select kéo ngang được. Trần tính theo bề ngang grid trừ column-gap và
   chỗ tối thiểu cho cột phải (console + execute). */
const SELECT_MIN_WIDTH = 220;
const RIGHT_COLUMN_MIN_WIDTH = 420;

export const SendingPage: React.FC = () => {
  const { commands, fetchCommands } = useCommands();
  const { status } = useEcuConnectionContext();
  const logs = useLogStreamContext();
  const [selectedCmd, setSelectedCmd] = useState<TxCommandWithPayloads | null>(null);
  const [overrides, setOverrides] = useState<Record<string, string>>({});
  const [selectedOptionNames, setSelectedOptionNames] = useState<Record<string, string>>({});
  const [searchQuery, setSearchQuery] = useState('');
  const [isSending, setIsSending] = useState(false);

  const gridRef = useRef<HTMLDivElement>(null);
  const dockRef = useRef<HTMLDivElement>(null);
  const executeRef = useRef<HTMLDivElement>(null);
  const payloadListRef = useRef<HTMLDivElement>(null);
  const selectRef = useRef<HTMLDivElement>(null);
  const executeChromeRef = useRef(EXECUTE_CHROME_FALLBACK);
  /* Khi người dùng đã tự kéo thì thôi không tự canh lại nữa. */
  const userResizedRef = useRef(false);
  const [dockHeight, setDockHeight] = useState(DOCK_DEFAULT_HEIGHT);
  /* null = chưa kéo lần nào, để nguyên bề rộng mặc định khai báo trong SCSS. */
  const [selectWidth, setSelectWidth] = useState<number | null>(null);

  useEffect(() => {
    fetchCommands();
  }, [fetchCommands]);

  /* Ghi chiều cao qua custom property thay vì style inline trên JSX, để phần
     còn lại của dock vẫn do SCSS module quản.
     Đặt trên grid chứ không trên thẻ log: biến này điều khiển track hàng 1
     của grid-template-rows, không phải height của thẻ. */
  useEffect(() => {
    gridRef.current?.style.setProperty('--console-dock-height', `${dockHeight}px`);
  }, [dockHeight]);

  /* null thì gỡ hẳn property để giá trị mặc định trong SCSS có hiệu lực,
     chứ không ghi đè bằng một con số px nào đó. */
  useEffect(() => {
    const grid = gridRef.current;
    if (!grid) return;
    if (selectWidth === null) grid.style.removeProperty('--select-col-width');
    else grid.style.setProperty('--select-col-width', `${selectWidth}px`);
  }, [selectWidth]);

  /* Khung thẻ Execute = chiều cao thẻ trừ chiều cao danh sách payload.
     Chỉ đo khi thẻ đang không tràn (scrollHeight <= clientHeight); lúc tràn
     thì con số này sai, nên giữ lại giá trị đo được gần nhất. */
  const measureExecuteChrome = () => {
    const card = executeRef.current;
    const list = payloadListRef.current;
    if (card && list && card.scrollHeight <= card.clientHeight + 1) {
      executeChromeRef.current = card.clientHeight - list.clientHeight;
    }
    return executeChromeRef.current;
  };

  const readRowGap = (grid: HTMLElement) => parseFloat(getComputedStyle(grid).rowGap) || 0;

  /* Chiều cao khả dụng lấy từ .main-content (cha của grid) chứ không từ
     chính grid. Grid dùng `height: 100%`; nếu vì lý do nào đó giá trị đó
     không phân giải được, clientHeight của grid chính là chiều cao nội dung
     — trần tính ra sẽ phình theo nội dung và càng kéo trang càng dài. Chiều
     cao của .main-content thì luôn là chỗ thật sự có. */
  const readAvailableHeight = (grid: HTMLElement) =>
    (grid.parentElement as HTMLElement | null)?.clientHeight ?? grid.clientHeight;
  const readColumnGap = (grid: HTMLElement) => parseFloat(getComputedStyle(grid).columnGap) || 0;

  const clampSelectWidth = useCallback((value: number) => {
    const grid = gridRef.current;
    if (!grid) return Math.max(value, SELECT_MIN_WIDTH);
    const max = Math.max(
      grid.clientWidth - readColumnGap(grid) - RIGHT_COLUMN_MIN_WIDTH,
      SELECT_MIN_WIDTH,
    );
    return Math.min(Math.max(value, SELECT_MIN_WIDTH), max);
  }, []);

  const clampDockHeight = useCallback((value: number) => {
    const grid = gridRef.current;
    if (!grid) return Math.max(value, DOCK_MIN_HEIGHT);
    /* clientHeight chứ không phải getBoundingClientRect: grid có height:100%
       nên đây là chiều cao khả dụng thật, không bị phần nội dung tràn ra
       cộng thêm vào như bounding rect.
       Chỉ chừa lại đúng một đường kẻ cho Execute; phần nội dung bên trong
       bị cắt sạch nhờ overflow: hidden, và grid vẫn vừa đúng chiều cao khả
       dụng nên không sinh thanh cuộn. */
    const max = Math.max(
      readAvailableHeight(grid) - readRowGap(grid) - EXECUTE_COLLAPSED_HEIGHT,
      DOCK_MIN_HEIGHT,
    );
    return Math.min(Math.max(value, DOCK_MIN_HEIGHT), max);
  }, []);

  /* Đẩy dock chiếm hết phần Execute không dùng tới. Execute nằm ở hàng 1fr
     nên nó luôn lấp đầy hàng; nếu dock không chủ động nở ra thì chỗ thừa
     biến thành khoảng trống giữa danh sách payload và nút Send. */
  const fitDockToContent = useCallback(() => {
    const grid = gridRef.current;
    const list = payloadListRef.current;
    if (!grid) return;
    /* scrollHeight = toàn bộ nội dung danh sách, kể cả phần đang cuộn khuất,
       nên Execute được cấp đúng chỗ nó cần rồi mới tới lượt dock.
       Chưa chọn lệnh thì không có danh sách — cho dock ăn hết, clamp lo
       phần chặn trên. */
    const executeNeeds = list ? measureExecuteChrome() + list.scrollHeight : 0;
    setDockHeight(clampDockHeight(readAvailableHeight(grid) - readRowGap(grid) - executeNeeds));
  }, [clampDockHeight]);

  /* Thu nhỏ cửa sổ cũng làm trần tụt xuống, nên phải kẹp lại chứ không chỉ
     kẹp lúc kéo. clampDockHeight trả đúng giá trị cũ khi vẫn trong ngưỡng,
     React bỏ qua lần set đó nên không có vòng lặp với ResizeObserver. */
  useEffect(() => {
    const grid = gridRef.current;
    if (!grid || typeof ResizeObserver === 'undefined') return;
    const observer = new ResizeObserver(() => {
      setDockHeight(h => clampDockHeight(h));
      setSelectWidth(w => (w === null ? w : clampSelectWidth(w)));
    });
    observer.observe(grid);
    return () => observer.disconnect();
  }, [clampDockHeight, clampSelectWidth]);

  /* Canh lại mỗi khi đổi lệnh (số hàng payload đổi theo). useLayoutEffect để
     việc đo và set diễn ra trước lúc vẽ, không thấy dock nhảy một nhịp. */
  useLayoutEffect(() => {
    if (userResizedRef.current) return;
    fitDockToContent();
  }, [selectedCmd, fitDockToContent]);

  const handleSelectResizeStart = useCallback((e: React.PointerEvent<HTMLDivElement>) => {
    e.preventDefault();
    const startX = e.clientX;
    const startWidth = selectRef.current?.getBoundingClientRect().width ?? SELECT_MIN_WIDTH;

    const onMove = (ev: PointerEvent) => {
      // Thanh kéo ở mép phải cột Select: kéo sang phải thì cột rộng ra.
      setSelectWidth(clampSelectWidth(startWidth + (ev.clientX - startX)));
    };
    const onUp = () => {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      document.body.classList.remove('resizing-col');
    };

    document.body.classList.add('resizing-col');
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
  }, [clampSelectWidth]);

  const handleDockResizeStart = useCallback((e: React.PointerEvent<HTMLDivElement>) => {
    e.preventDefault();
    const startY = e.clientY;
    const startHeight = dockRef.current?.getBoundingClientRect().height ?? DOCK_DEFAULT_HEIGHT;

    const onMove = (ev: PointerEvent) => {
      userResizedRef.current = true;
      // Dock nằm trên cùng: kéo con trỏ xuống dưới thì dock cao thêm.
      setDockHeight(clampDockHeight(startHeight + (ev.clientY - startY)));
    };
    const onUp = () => {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      document.body.classList.remove('resizing-dock');
    };

    document.body.classList.add('resizing-dock');
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
  }, [clampDockHeight]);

  const handleSelect = async (cmd: TxCommand) => {
    try {
      const res = await commandApi.getCommand(cmd.id);
      const full = res.data;
      setSelectedCmd(full);
      const initialOverrides: Record<string, string> = {};
      const initialOptionNames: Record<string, string> = {};
      full.payloads.forEach(p => {
        if (!p.id) return;
        if (p.type === 'INPUT') {
          initialOverrides[p.id] = p.value || '';
        } else {
          initialOverrides[p.id] = p.options[0]?.value || '';
          initialOptionNames[p.id] = p.options[0]?.name || '';
        }
      });
      setOverrides(initialOverrides);
      setSelectedOptionNames(initialOptionNames);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Failed to load command details.'));
    }
  };

  const handleOverrideChange = (payloadId: string, val: string) => {
    setOverrides(prev => ({ ...prev, [payloadId]: val }));
  };

  const sortedPayloads = selectedCmd ? [...selectedCmd.payloads].sort((a, b) => a.sequence - b.sequence) : [];

  const handleSend = async () => {
    if (!selectedCmd) return;

    // Catch bad values before they reach the wire — the same rules the backend enforces.
    const result = buildTxFrame(selectedCmd, overrides);
    if (!result.ok) {
      toast.error(result.error);
      return;
    }

    // The API keys the payload by field name, while the form keys it by field id.
    const payload: Record<string, string> = {};
    sortedPayloads.forEach(p => {
      if (p.id) payload[p.name] = overrides[p.id] ?? '';
    });

    setIsSending(true);
    try {
      const res = await ecuApi.sendCustomCommand(selectedCmd.id, payload);
      // Report the frame the backend actually wrote, COBS included.
      toast.success(`TX → ${res.data.frame_hex.match(/.{1,2}/g)?.join(' ')}`, { autoClose: 8000 });
    } catch (err) {
      toast.error(getErrorMessage(err, 'Failed to send command'));
    } finally {
      setIsSending(false);
    }
  };

  const filteredCommands = commands.filter(c => {
    const q = searchQuery.toLowerCase();
    return (
      c.name.toLowerCase().includes(q) ||
      (c.description && c.description.toLowerCase().includes(q)) ||
      c.opcode.toString().includes(q) ||
      toHexString(c.opcode, 2).toLowerCase().includes(q.replace(/^0x/, ''))
    );
  });

  return (
    <div className={cx('sending-grid')} ref={gridRef}>
      {/* DOCK: cùng luồng log mà Dashboard hiển thị, neo trên cùng để frame
          vừa gửi và phản hồi của ECU luôn trong tầm mắt. */}
      <div className={cx('card', 'log-card')} ref={dockRef}>
        <div
          className={cx('dock-resizer')}
          onPointerDown={handleDockResizeStart}
          role="separator"
          aria-orientation="horizontal"
          aria-label="Resize console log"
        />
        <h2 className={cx('card-title')}><Terminal size={20} /> Console log</h2>
        <LogTerminal logs={logs} className={cx('log-card-terminal')} />
      </div>

      {/* LEFT COLUMN: Command Selection */}
      <div className={cx('card', 'select-card')} ref={selectRef}>
        <div
          className={cx('col-resizer')}
          onPointerDown={handleSelectResizeStart}
          role="separator"
          aria-orientation="vertical"
          aria-label="Resize command list"
        />
        <h2 className={cx('card-title')}><MousePointerClick size={20} /> Select Command</h2>

        <div className={cx('search-wrap', 'search-wrap-full')}>
          <Search size={16} className={cx('search-icon')} />
          <input
            type="text"
            className={cx('form-control')}
            placeholder="Search commands..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>

        <div className={cx('commands-list-col')}>
          {filteredCommands.map(c => (
            <div
              key={c.id}
              className={cx('selectable-cmd', { selected: selectedCmd?.id === c.id })}
              onClick={() => handleSelect(c)}
            >
              <div className={cx('cmd-name')}>
                <span className={cx('cmd-name-text')}>{c.name}</span>
                <span className={cx('cmd-opcode')}>(0x{toHexString(c.opcode, 2)})</span>
              </div>
              {c.description && <div className={cx('cmd-desc')}>{c.description}</div>}
            </div>
          ))}
          {commands.length > 0 && filteredCommands.length === 0 && (
            <div className={cx('list-empty')}>No matching commands.</div>
          )}
          {commands.length === 0 && <div className={cx('list-empty')}>No commands configured.</div>}
        </div>
      </div>

      {/* RIGHT COLUMN: Execute Command & Send to ECU */}
      <div className={cx('card', 'execute-card')} ref={executeRef}>
        <h2 className={cx('card-title')}><Zap size={20} /> Execute Command</h2>

        {!selectedCmd ? (
          <div className={cx('empty-selection')}>
            <MousePointerClick size={32} className={cx('empty-selection-icon')} />
            Select a command from the left panel
          </div>
        ) : (
          <div className={cx('execute-body')}>
            <div className={cx('cmd-summary')}>
              <h3 className={cx('cmd-summary-title')}>
                {selectedCmd.name}{' '}
                <span style={{ fontSize: '0.8em', opacity: 0.75, fontWeight: 'normal' }}>
                  (Opcode: 0x{toHexString(selectedCmd.opcode, 2)})
                </span>
              </h3>
              <div className={cx('cmd-summary-desc')}>
                {selectedCmd.description || 'No description provided for this command.'}
              </div>
            </div>

            {/* Payload fields */}
            <div className={cx('payload-fields-list')} ref={payloadListRef}>
              {sortedPayloads.map(p => (
                <div key={p.id} className={cx('override-row')}>
                  <label className={cx('override-key')}>
                    <span className={cx('override-key-inner')}>
                      {p.name}
                      {p.description && (
                        <Tooltip content={p.description}>
                          <Info size={14} />
                        </Tooltip>
                      )}
                    </span>
                  </label>
                  <div className={cx('override-val')}>
                    {p.type === 'SELECT' ? (
                      <CustomSelect
                        value={p.id ? (selectedOptionNames[p.id] ?? p.options[0]?.name ?? '') : ''}
                        onChange={optName => {
                          const pid = p.id;
                          if (!pid) return;
                          setSelectedOptionNames(prev => ({ ...prev, [pid]: optName }));
                          const opt = p.options.find(o => o.name === optName);
                          if (opt) handleOverrideChange(pid, opt.value);
                        }}
                        options={p.options.map(o => ({ label: o.name, value: o.name }))}
                      />
                    ) : (
                      <input
                        type="text"
                        className={cx('form-control')}
                        value={p.id ? overrides[p.id] ?? '' : ''}
                        placeholder={`Decimal (0-${maxValueForSize(p.size)})`}
                        onChange={e => p.id && handleOverrideChange(p.id, e.target.value.replace(/[^0-9]/g, ''))}
                      />
                    )}
                  </div>
                </div>
              ))}
              {sortedPayloads.length === 0 && (
                <div className={cx('list-empty', 'italic')}>This command has no payload fields.</div>
              )}
            </div>

            {!status?.connected && (
              <div className={cx('send-note')}>
                No open port — connect to one on the Parameters screen first.
              </div>
            )}

            <button
              className={cx('btn', 'btn-primary', 'btn-send')}
              onClick={handleSend}
              disabled={isSending || !status?.connected}
              title={status?.connected ? 'Send this command to the ECU' : 'Connect to a port first'}
            >
              <Send size={18} /> {isSending ? 'Sending…' : 'Send to ECU'}
            </button>
          </div>
        )}
      </div>

    </div>
  );
};
