import { EcuLogEntry, RxCommandWithPayloads, RxPayload, RxPayloadOption } from '../types';
import { toHexString } from './hexUtils';

export interface PayloadWatchLeaf {
  kind: 'leaf';
  label: string;
  value: string | null;
  receivedAt: string | null;
}

export interface PayloadWatchGroup {
  kind: 'group';
  label: string;
  children: PayloadWatchNode[];
}

export type PayloadWatchNode = PayloadWatchLeaf | PayloadWatchGroup;

export interface PayloadWatchCommand {
  key: string;
  commandName: string;
  /** Top-level payload field count, from the command's own schema. */
  payloadCount: number;
  /** How many of those payloads break down into bit flags. */
  bitFieldCount: number;
  fields: PayloadWatchNode[];
}

/** Same label the RX dispatcher writes into `parsed_data.command`. */
const commandLabelOf = (cmd: RxCommandWithPayloads): string => `${cmd.name} (0x${toHexString(cmd.opcode, 2)})`;

const asRecord = (raw: unknown): Record<string, unknown> =>
  raw !== null && typeof raw === 'object' ? (raw as Record<string, unknown>) : {};

const buildLeaf = (label: string, raw: unknown, receivedAt: string | null): PayloadWatchLeaf =>
  raw === undefined || raw === null
    ? { kind: 'leaf', label, value: null, receivedAt: null }
    : { kind: 'leaf', label, value: String(raw), receivedAt };

const buildOptionNode = (opt: RxPayloadOption, raw: unknown, receivedAt: string | null): PayloadWatchNode =>
  opt.bits.length === 0
    ? buildLeaf(opt.name, raw, receivedAt)
    : { kind: 'group', label: opt.name, children: opt.bits.map(b => buildLeaf(b.name, asRecord(raw)[b.name], receivedAt)) };

/**
 * One node per payload, shaped to match the backend decoder
 * (`rx_payload_parser.py`): INPUT is a single leaf named after the payload;
 * SELECT nests one level per option, and again per bit when the option is
 * split into bit flags. `raw` is the value decoded for this payload, or
 * undefined before any frame has arrived — either way the same shape comes
 * out, just with every leaf value null.
 */
const buildPayloadNode = (p: RxPayload, raw: unknown, receivedAt: string | null): PayloadWatchNode =>
  p.type === 'INPUT'
    ? buildLeaf(p.name, raw, receivedAt)
    : { kind: 'group', label: p.name, children: p.options.map(o => buildOptionNode(o, asRecord(raw)[o.name], receivedAt)) };

/**
 * Latest decoded value of every payload of the watched RX commands, grouped
 * one entry per command so the UI can render a collapsible card per command
 * instead of a flat row per field. Each command's `fields` is a tree that
 * mirrors its payload schema, so sibling bit flags (e.g. engine_flags.FLAGS.*)
 * render once under a shared group label instead of repeating the full path.
 *
 * Matches on the full label rather than the opcode: the registry resolves a
 * command by opcode *and* data length, so two RX commands may share an opcode.
 * Walks the feed newest-first and stops once every watched command is found.
 */
export const groupedPayloadRows = (logs: EcuLogEntry[], watched: RxCommandWithPayloads[]): PayloadWatchCommand[] => {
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

  return watched.map((cmd): PayloadWatchCommand => {
    const payloadCount = cmd.payloads.length;
    const bitFieldCount = cmd.payloads.filter(p => p.type === 'SELECT' && p.options.some(o => o.bits.length > 0)).length;

    const log = latestByLabel.get(commandLabelOf(cmd));
    const parsed = log && typeof log.parsed_data === 'object' ? log.parsed_data : null;
    const data = parsed?.data ?? {};
    const receivedAt = log?.timestamp ?? null;

    const fields = cmd.payloads.map(p => buildPayloadNode(p, data[p.name], receivedAt));

    return { key: cmd.id, commandName: cmd.name, payloadCount, bitFieldCount, fields };
  });
};
