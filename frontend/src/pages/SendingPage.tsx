import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { toast } from 'react-toastify';
import { commandApi } from '../api/commandApi';
import { ecuApi } from '../api/ecuApi';
import { useCommands } from '../hooks/useCommands';
import { useEcuConnectionContext } from '../contexts/EcuConnectionContext';
import { useLogStreamContext } from '../contexts/LogStreamContext';
import { TxCommand, TxCommandWithPayloads } from '../types';
import { Send, Zap, Search, Info, Terminal } from 'lucide-react';
import { CustomSelect } from '../components/common/CustomSelect';
import { LogTerminal } from '../components/common/LogTerminal';
import { Tooltip } from '../components/common/Tooltip';
import { HexDecTriggerButton } from '../components/common/HexDecTriggerButton';
import { maxValueForSize, toHexString } from '../utils/hexUtils';
import { buildTxFrame } from '../utils/frameBuilder';
import { getErrorMessage } from '../utils/errorUtils';
import classNames from 'classnames/bind';
import styles from '../assets/styles/SendingPage.module.scss';

const cx = classNames.bind(styles);

/* Cột trái (search + execute) kéo ngang được. Trần tính theo bề ngang grid
   trừ column-gap và chỗ tối thiểu phải chừa cho console bên phải. */
const COMMAND_MIN_WIDTH = 280;
const CONSOLE_MIN_WIDTH = 360;
/* Giới hạn số gợi ý hiện ra, để danh sách không dài quá màn hình. */
const MAX_SUGGESTIONS = 8;

export const SendingPage: React.FC = () => {
  const { commands, fetchCommands } = useCommands();
  const { status } = useEcuConnectionContext();
  const { logs, clearLogs } = useLogStreamContext();
  const [selectedCmd, setSelectedCmd] = useState<TxCommandWithPayloads | null>(null);
  const [overrides, setOverrides] = useState<Record<string, string>>({});
  const [selectedOptionNames, setSelectedOptionNames] = useState<Record<string, string>>({});
  const [isSending, setIsSending] = useState(false);

  const [query, setQuery] = useState('');
  const [isSuggestOpen, setIsSuggestOpen] = useState(false);
  /* -1 = chưa chọn gợi ý nào; Enter lúc đó sẽ lấy gợi ý đầu tiên. */
  const [highlight, setHighlight] = useState(-1);

  const gridRef = useRef<HTMLDivElement>(null);
  const commandCardRef = useRef<HTMLDivElement>(null);
  const searchBoxRef = useRef<HTMLDivElement>(null);
  const [commandWidth, setCommandWidth] = useState<number | null>(null);

  useEffect(() => {
    fetchCommands();
  }, [fetchCommands]);

  /* --- Cột trái kéo ngang --- */

  const readColumnGap = (grid: HTMLElement) => parseFloat(getComputedStyle(grid).columnGap) || 0;

  const clampCommandWidth = useCallback((value: number) => {
    const grid = gridRef.current;
    if (!grid) return Math.max(value, COMMAND_MIN_WIDTH);
    const max = Math.max(
      grid.clientWidth - readColumnGap(grid) - CONSOLE_MIN_WIDTH,
      COMMAND_MIN_WIDTH,
    );
    return Math.min(Math.max(value, COMMAND_MIN_WIDTH), max);
  }, []);

  /* null thì gỡ hẳn property để giá trị mặc định trong SCSS có hiệu lực,
     chứ không ghi đè bằng một con số px nào đó. */
  useEffect(() => {
    const grid = gridRef.current;
    if (!grid) return;
    if (commandWidth === null) grid.style.removeProperty('--command-col-width');
    else grid.style.setProperty('--command-col-width', `${commandWidth}px`);
  }, [commandWidth]);

  /* Thu nhỏ cửa sổ cũng làm trần tụt xuống, nên phải kẹp lại chứ không chỉ
     kẹp lúc kéo. clampCommandWidth trả đúng giá trị cũ khi vẫn trong ngưỡng,
     React bỏ qua lần set đó nên không có vòng lặp với ResizeObserver. */
  useEffect(() => {
    const grid = gridRef.current;
    if (!grid || typeof ResizeObserver === 'undefined') return;
    const observer = new ResizeObserver(() => {
      setCommandWidth(w => (w === null ? w : clampCommandWidth(w)));
    });
    observer.observe(grid);
    return () => observer.disconnect();
  }, [clampCommandWidth]);

  const handleColResizeStart = useCallback((e: React.PointerEvent<HTMLDivElement>) => {
    e.preventDefault();
    const startX = e.clientX;
    const startWidth = commandCardRef.current?.getBoundingClientRect().width ?? COMMAND_MIN_WIDTH;

    const onMove = (ev: PointerEvent) => {
      // Thanh kéo ở mép phải cột trái: kéo sang phải thì cột rộng ra.
      setCommandWidth(clampCommandWidth(startWidth + (ev.clientX - startX)));
    };
    const onUp = () => {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      document.body.classList.remove('resizing-col');
    };

    document.body.classList.add('resizing-col');
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
  }, [clampCommandWidth]);

  /* --- Ô tìm lệnh có gợi ý --- */

  const suggestions = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return commands.slice(0, MAX_SUGGESTIONS);
    const hex = q.replace(/^0x/, '');
    return commands
      .filter(c =>
        c.name.toLowerCase().includes(q) ||
        c.opcode.toString() === q ||
        toHexString(c.opcode, 2).toLowerCase().includes(hex),
      )
      .slice(0, MAX_SUGGESTIONS);
  }, [commands, query]);

  /* Gõ lại thì chỉ số highlight cũ không còn trỏ đúng gợi ý nào nữa. */
  useEffect(() => {
    setHighlight(-1);
  }, [query]);

  /* Bấm ra ngoài thì đóng danh sách gợi ý. Dùng pointerdown chứ không click:
     nó bắn trước khi input mất focus, nên danh sách không nháy một nhịp. */
  useEffect(() => {
    if (!isSuggestOpen) return;
    const onPointerDown = (e: PointerEvent) => {
      if (!searchBoxRef.current?.contains(e.target as Node)) setIsSuggestOpen(false);
    };
    document.addEventListener('pointerdown', onPointerDown);
    return () => document.removeEventListener('pointerdown', onPointerDown);
  }, [isSuggestOpen]);

  const handleSelect = async (cmd: TxCommand) => {
    setQuery(cmd.name);
    setIsSuggestOpen(false);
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

  const handleSearchKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (!isSuggestOpen) {
        setIsSuggestOpen(true);
        return;
      }
      if (suggestions.length === 0) return;
      const step = e.key === 'ArrowDown' ? 1 : -1;
      setHighlight(i => (i + step + suggestions.length) % suggestions.length);
      return;
    }

    if (e.key === 'Enter') {
      e.preventDefault();
      // Chưa di chuyển trong danh sách thì Enter lấy kết quả khớp đầu tiên.
      const picked = suggestions[highlight >= 0 ? highlight : 0];
      if (picked) handleSelect(picked);
      return;
    }

    if (e.key === 'Escape') {
      setIsSuggestOpen(false);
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

  return (
    <div className={cx('sending-grid')} ref={gridRef}>
      {/* CỘT TRÁI: tìm lệnh, rồi điền payload ngay bên dưới. */}
      <div className={cx('card', 'command-card')} ref={commandCardRef}>
        <div
          className={cx('col-resizer')}
          onPointerDown={handleColResizeStart}
          role="separator"
          aria-orientation="vertical"
          aria-label="Resize command panel"
        />

        <h2 className={cx('card-title')}>
          <Zap size={20} /> Execute
          {selectedCmd && <span className={cx('card-title-cmd')}>· {selectedCmd.name}</span>}
        </h2>

        <div className={cx('search-box')} ref={searchBoxRef}>
          <div className={cx('search-wrap')}>
            <Search size={16} className={cx('search-icon')} />
            <input
              type="text"
              className={cx('form-control')}
              placeholder="Search a command, then press Enter…"
              value={query}
              onChange={e => { setQuery(e.target.value); setIsSuggestOpen(true); }}
              onFocus={() => setIsSuggestOpen(true)}
              onKeyDown={handleSearchKeyDown}
              role="combobox"
              aria-expanded={isSuggestOpen}
              aria-controls="command-suggestions"
              aria-autocomplete="list"
              aria-activedescendant={highlight >= 0 ? `command-suggestion-${highlight}` : undefined}
            />
          </div>

          {isSuggestOpen && (
            <ul className={cx('suggest-list')} id="command-suggestions" role="listbox">
              {suggestions.map((c, i) => (
                <li
                  key={c.id}
                  id={`command-suggestion-${i}`}
                  role="option"
                  aria-selected={i === highlight}
                  className={cx('suggest-item', { active: i === highlight })}
                  /* pointerdown chứ không click: click bắn sau blur của input,
                     lúc đó danh sách đã đóng và lựa chọn bị mất. */
                  onPointerDown={e => { e.preventDefault(); handleSelect(c); }}
                  onMouseEnter={() => setHighlight(i)}
                >
                  <span className={cx('suggest-name')}>{c.name}</span>
                  <span className={cx('suggest-opcode')}>0x{toHexString(c.opcode, 2)}</span>
                </li>
              ))}
              {suggestions.length === 0 && (
                <li className={cx('suggest-empty')}>
                  {commands.length === 0 ? 'No commands configured.' : 'No matching commands.'}
                </li>
              )}
            </ul>
          )}
        </div>

        {!selectedCmd ? (
          <div className={cx('empty-selection')}>
            <Search size={32} className={cx('empty-selection-icon')} />
            Search a command and press Enter to load its payload
          </div>
        ) : (
          <div className={cx('execute-body')}>
            {/* Opcode + mô tả nằm chung một dòng; tên lệnh đã lên card-title. */}
            <div className={cx('cmd-summary')}>
              <span className={cx('cmd-summary-opcode')}>
                0x{toHexString(selectedCmd.opcode, 2)}
                <HexDecTriggerButton value={selectedCmd.opcode} label={`${selectedCmd.name} opcode`} />
              </span>
              <span
                className={cx('cmd-summary-desc')}
                title={selectedCmd.description || undefined}
              >
                {selectedCmd.description || 'No description provided for this command.'}
              </span>
            </div>

            {/* Payload fields */}
            <div className={cx('payload-fields-list')}>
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
                      {p.type !== 'SELECT' && (
                        <HexDecTriggerButton
                          value={p.id && overrides[p.id] ? parseInt(overrides[p.id], 10) : undefined}
                          label={p.name}
                          onApply={v => p.id && handleOverrideChange(p.id, v)}
                        />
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

      {/* CỘT PHẢI: console log, cao trọn chiều cao trang. */}
      <div className={cx('card', 'log-card')}>
        <h2 className={cx('card-title')}><Terminal size={20} /> Console log</h2>
        <LogTerminal logs={logs} className={cx('log-card-terminal')} onClear={clearLogs} />
      </div>
    </div>
  );
};
