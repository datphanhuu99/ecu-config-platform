import { EcuLogEntry, RxCommand } from '../types';
import { toHexString } from './hexUtils';

export interface PayloadWatchRow {
  key: string;
  commandName: string;
  /** Dotted path for SELECT fields, which decode as nested bit groups. */
  payload: string;
  /** null until a decoded frame for the command has been seen. */
  value: string | null;
  receivedAt: string | null;
}

/** Same label the RX dispatcher writes into `parsed_data.command`. */
const commandLabelOf = (cmd: RxCommand): string => `${cmd.name} (0x${toHexString(cmd.opcode, 2)})`;

const flattenDecoded = (data: Record<string, unknown>, prefix = ''): [string, string][] =>
  Object.entries(data).flatMap(([key, value]): [string, string][] => {
    const path = prefix ? `${prefix}.${key}` : key;
    return value !== null && typeof value === 'object'
      ? flattenDecoded(value as Record<string, unknown>, path)
      : [[path, String(value)]];
  });

/**
 * Latest decoded value of every payload of the watched RX commands.
 *
 * Matches on the full label rather than the opcode: the registry resolves a
 * command by opcode *and* data length, so two RX commands may share an opcode.
 * Walks the feed newest-first and stops once every watched command is found.
 */
export const latestPayloadRows = (logs: EcuLogEntry[], watched: RxCommand[]): PayloadWatchRow[] => {
  const latestByLabel = new Map<string, EcuLogEntry>();
  const wantedLabels = new Set(watched.map(commandLabelOf));

  for (let i = logs.length - 1; i >= 0 && latestByLabel.size < wantedLabels.size; i--) {
    const log = logs[i];
    const parsed = typeof log.parsed_data === 'object' ? log.parsed_data : null;
    if (log.direction !== 'RX' || !parsed?.success || !parsed.data || !parsed.command) continue;
    if (wantedLabels.has(parsed.command) && !latestByLabel.has(parsed.command)) {
      latestByLabel.set(parsed.command, log);
    }
  }

  return watched.flatMap((cmd): PayloadWatchRow[] => {
    const log = latestByLabel.get(commandLabelOf(cmd));
    const parsed = log && typeof log.parsed_data === 'object' ? log.parsed_data : null;

    if (!log || !parsed?.data) {
      return [{ key: cmd.id, commandName: cmd.name, payload: '—', value: null, receivedAt: null }];
    }

    return flattenDecoded(parsed.data).map(([payload, value]) => ({
      key: `${cmd.id}:${payload}`,
      commandName: cmd.name,
      payload,
      value,
      receivedAt: log.timestamp,
    }));
  });
};
