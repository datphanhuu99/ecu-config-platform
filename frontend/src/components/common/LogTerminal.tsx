import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ArrowDown, Eye, EyeOff, Trash2 } from 'lucide-react';
import { EcuLogEntry, ParsedFrameData } from '../../types';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/common/LogTerminal.module.scss';

const cx = classNames.bind(styles);

/** Slack a user is allowed to have from the bottom and still count as pinned. */
const STICK_TO_BOTTOM_PX = 40;

const HIDE_HEX_KEY = 'ecu.log-hide-hex';

const readHideHex = (): boolean => {
  try {
    return localStorage.getItem(HIDE_HEX_KEY) === 'true';
  } catch {
    return false;
  }
};

interface Props {
  logs: EcuLogEntry[];
  /** Lets a page size the terminal; without it the default height applies. */
  className?: string;
  /** Khi có, hiện nút dọn log ở góc trên phải của khung. */
  onClear?: () => void;
}

const newestIdOf = (logs: EcuLogEntry[]): string => logs[logs.length - 1]?.id ?? '';

/** Legacy entries may carry a bare string instead of the envelope; those decode to nothing. */
const envelopeOf = (log: EcuLogEntry): ParsedFrameData | null =>
  typeof log.parsed_data === 'object' ? log.parsed_data : null;

/** Bit groups arrive nested one level per SELECT option, so render them inline. */
const formatValue = (value: unknown): string =>
  value !== null && typeof value === 'object'
    ? `{${Object.entries(value as Record<string, unknown>).map(([k, v]) => `${k}=${formatValue(v)}`).join(' ')}}`
    : String(value);

const decodedTextOf = (parsed: ParsedFrameData | null): string =>
  parsed?.data
    ? Object.entries(parsed.data).map(([key, value]) => `${key}=${formatValue(value)}`).join('  ')
    : '';

/**
 * A decoded frame is named by `command`; a rejected one explains itself in
 * `message` — bad CRC, unknown opcode or a length the RX schema does not match.
 * Showing the message in place of the name keeps the reason on the first line,
 * where it is the only thing worth reading about that frame.
 */
const headlineOf = (parsed: ParsedFrameData | null): string => {
  if (!parsed) return 'Unknown';
  return (parsed.success ? parsed.command : parsed.message ?? parsed.command) ?? 'Unknown';
};

/**
 * The frame feed on its own, so any screen can embed it.
 *
 * Behaves like a stream chat: new frames land at the bottom and the view
 * follows them, but scrolling up to read history pins the view and swaps the
 * follow for a counter, so the line you are reading never jumps away.
 */
export const LogTerminal: React.FC<Props> = ({ logs, className, onClear }) => {
  const scrollRef = useRef<HTMLDivElement>(null);
  const seenIdRef = useRef<string>('');
  const [isFollowing, setIsFollowing] = useState(true);
  const [unread, setUnread] = useState(0);
  const [isHexHidden, setIsHexHidden] = useState(readHideHex);

  useEffect(() => {
    try {
      localStorage.setItem(HIDE_HEX_KEY, String(isHexHidden));
    } catch {
      /* storage blocked or full — the choice just won't survive a reload */
    }
  }, [isHexHidden]);

  const hexToggleLabel = isHexHidden ? 'Show raw frames' : 'Hide raw frames';

  const scrollToBottom = useCallback(() => {
    const scroller = scrollRef.current;
    if (!scroller) return;
    scroller.scrollTop = scroller.scrollHeight;
  }, []);

  const jumpToLatest = useCallback(() => {
    setIsFollowing(true);
    setUnread(0);
    seenIdRef.current = newestIdOf(logs);
    scrollToBottom();
  }, [logs, scrollToBottom]);

  const handleScroll = useCallback(() => {
    const scroller = scrollRef.current;
    if (!scroller) return;

    const distanceFromBottom = scroller.scrollHeight - scroller.scrollTop - scroller.clientHeight;
    const atBottom = distanceFromBottom <= STICK_TO_BOTTOM_PX;

    setIsFollowing(atBottom);
    if (atBottom) {
      setUnread(0);
      seenIdRef.current = newestIdOf(logs);
    }
  }, [logs]);

  useEffect(() => {
    const newestId = newestIdOf(logs);

    if (isFollowing) {
      seenIdRef.current = newestId;
      scrollToBottom();
      return;
    }

    // Since IDs are UUIDs, we count backward to find the last seen ID.
    // If not found, it means the buffer rolled over or the backend restarted.
    let unreadCount = 0;
    for (let i = logs.length - 1; i >= 0; i--) {
      if (logs[i].id === seenIdRef.current) break;
      unreadCount++;
    }
    setUnread(unreadCount);
  }, [logs, isFollowing, scrollToBottom]);

  return (
    <div className={cx('chat', className)}>
      {/* Chỉ hiện khi có log — khung rỗng thì các nút chẳng làm được gì. */}
      {logs.length > 0 && (
        <div className={cx('chat-actions')}>
          <button
            type="button"
            className={cx('action-btn')}
            onClick={() => setIsHexHidden(hidden => !hidden)}
            title={hexToggleLabel}
            aria-label={hexToggleLabel}
          >
            {isHexHidden ? <EyeOff size={14} /> : <Eye size={14} />}
          </button>
          {onClear && (
            <button
              type="button"
              className={cx('action-btn', 'clear-btn')}
              onClick={onClear}
              title="Clear console"
              aria-label="Clear console"
            >
              <Trash2 size={14} />
            </button>
          )}
        </div>
      )}

      <div className={cx('chat-scroll')} ref={scrollRef} onScroll={handleScroll}>
        {logs.map(log => {
          const parsed = envelopeOf(log);
          const decoded = decodedTextOf(parsed);

          return (
            <div key={log.id} className={cx('chat-row')}>
              <span className={cx('chat-time')}>{new Date(log.timestamp).toLocaleTimeString()}</span>
              <span className={cx('chat-badge', `badge-${log.direction.toLowerCase()}`)}>{log.direction}</span>
              <span className={cx('chat-body')}>
                <span className={cx('chat-command', { failed: !parsed?.success })}>{headlineOf(parsed)}</span>
                {!isHexHidden && <span className={cx('chat-hex')}>{log.raw_frame_hex}</span>}
                {decoded && <span className={cx('chat-data')}>{decoded}</span>}
              </span>
            </div>
          );
        })}
        {logs.length === 0 && <div className={cx('chat-empty')}>No logs available...</div>}
      </div>

      {!isFollowing && (
        <button type="button" className={cx('jump-pill')} onClick={jumpToLatest}>
          <ArrowDown size={14} />
          {unread > 0 ? `${unread} new frames` : 'Jump to latest'}
        </button>
      )}
    </div>
  );
};
