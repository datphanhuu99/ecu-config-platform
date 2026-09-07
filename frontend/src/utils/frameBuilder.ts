import { Payload, TxCommandWithPayloads } from '../types';
import { calculateCrc16, toHexString } from './hexUtils';
import { firstIssueMessage, payloadValueSchema } from '../validations/txCommand';

export type FrameResult =
  | { ok: true; frame: string }
  | { ok: false; error: string };

const sortedPayloadsOf = (cmd: TxCommandWithPayloads): Payload[] =>
  [...cmd.payloads].sort((a, b) => a.sequence - b.sequence);

export const buildTxFrame = (cmd: TxCommandWithPayloads, overrides: Record<number, string>): FrameResult => {
  let dataHex = '';
  for (const p of sortedPayloadsOf(cmd)) {
    const raw = p.id ? overrides[p.id] : undefined;
    const parsed = payloadValueSchema(p).safeParse(raw ?? '');
    if (!parsed.success) {
      return { ok: false, error: firstIssueMessage(parsed.error) };
    }
    dataHex += toHexString(Number(parsed.data), p.size * 2);
  }

  const len = sortedPayloadsOf(cmd).reduce((sum, p) => sum + p.size, 0);
  const body = toHexString(cmd.id, 2) + toHexString(len, 4) + dataHex;
  const crc = calculateCrc16(body);
  return { ok: true, frame: body + toHexString(crc, 4) };
};
