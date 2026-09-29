import { useEffect, useState } from 'react';
import { API_URL } from '../api/httpClient';
import { EcuLogEntry } from '../types';

/** Far more than the backend's 200-entry ring, so the console builds real history. */
const MAX_CONSOLE_ENTRIES = 2000;
const RECONNECT_MIN_MS = 1000;
const RECONNECT_MAX_MS = 15000;

const LOG_STREAM_URL = `${API_URL.replace(/^http/, 'ws')}/api/v1/ecu/ws/logs`;

type StreamMessage =
  | { type: 'snapshot'; entries: EcuLogEntry[] }
  | { type: 'entry'; entry: EcuLogEntry };

/**
 * Soi payload WebSocket trong devtools khi test giao thức: in cả entry thô lẫn
 * envelope parsed_data để đối chiếu với output của ecu_simulator.
 * Chỉ chạy ở dev — `import.meta.env.DEV` là hằng số lúc build nên cả khối này
 * bị loại khỏi bundle production.
 */
const logIncoming = (message: StreamMessage): void => {
  if (!import.meta.env.DEV) return;

  if (message.type === 'snapshot') {
    console.log(`[ws] snapshot — ${message.entries.length} entry`, message.entries);
    return;
  }

  const { entry } = message;
  const parsed = typeof entry.parsed_data === 'object' ? entry.parsed_data : null;
  console.groupCollapsed(
    `[ws] #${entry.id} ${entry.direction} ${parsed?.success ? parsed.command : parsed?.message ?? 'unparsed'}`,
  );
  console.log('raw_frame_hex:', entry.raw_frame_hex);
  console.log('parsed_data  :', parsed ?? entry.parsed_data);
  console.log('JSON         :', JSON.stringify(entry, null, 2));
  console.groupEnd();
};

/** Union of what is on screen and what the server sent, oldest first, capped. */
const mergeEntries = (current: EcuLogEntry[], incoming: EcuLogEntry[]): EcuLogEntry[] => {
  const byId = new Map(current.map(log => [log.id, log]));
  incoming.forEach(log => byId.set(log.id, log));
  return [...byId.values()].sort((a, b) => a.id - b.id).slice(-MAX_CONSOLE_ENTRIES);
};

/**
 * Live console feed over WS /ecu/ws/logs: a snapshot of the buffer on connect,
 * then every TX and RX frame as it happens. Reconnects on its own so a backend
 * restart only costs a gap, not a page reload.
 */
export const useLogStream = (): EcuLogEntry[] => {
  const [logs, setLogs] = useState<EcuLogEntry[]>([]);

  useEffect(() => {
    let cancelled = false;
    let socket: WebSocket | null = null;
    let reconnectTimer: number | undefined;
    let reconnectDelayMs = RECONNECT_MIN_MS;

    const applySnapshot = (entries: EcuLogEntry[]) => {
      setLogs(previous => {
        const newestOnScreen = previous[previous.length - 1]?.id ?? 0;
        const newestInSnapshot = entries[entries.length - 1]?.id ?? 0;
        // Ids restart at 1 when the backend restarts, so an older-looking
        // snapshot means a fresh buffer rather than entries we already hold.
        return newestInSnapshot < newestOnScreen ? entries : mergeEntries(previous, entries);
      });
    };

    const applyEntry = (entry: EcuLogEntry) => {
      setLogs(previous => {
        const newest = previous[previous.length - 1];
        // The server subscribes us before sending the snapshot, so the same
        // entry can arrive twice; ids only ever grow within one backend run.
        if (newest && newest.id >= entry.id) return previous;
        return [...previous, entry].slice(-MAX_CONSOLE_ENTRIES);
      });
    };

    const connect = () => {
      socket = new WebSocket(LOG_STREAM_URL);

      socket.onopen = () => { reconnectDelayMs = RECONNECT_MIN_MS; };

      socket.onmessage = event => {
        try {
          const message = JSON.parse(event.data) as StreamMessage;
          logIncoming(message);
          if (message.type === 'snapshot') applySnapshot(message.entries);
          else applyEntry(message.entry);
        } catch {
          // One unreadable frame must not tear down the stream.
        }
      };

      socket.onclose = () => {
        if (cancelled) return;
        // Backend restarting or network gone — back off so a dead server is
        // not hammered once a second.
        reconnectTimer = window.setTimeout(connect, reconnectDelayMs);
        reconnectDelayMs = Math.min(reconnectDelayMs * 2, RECONNECT_MAX_MS);
      };
    };

    connect();

    return () => {
      cancelled = true;
      if (reconnectTimer !== undefined) window.clearTimeout(reconnectTimer);
      socket?.close();
    };
  }, []);

  return logs;
};
