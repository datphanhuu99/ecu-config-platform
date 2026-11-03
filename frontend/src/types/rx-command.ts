export type RxPayloadType = 'SELECT' | 'INPUT';

export interface RxPayloadOptionBit {
  id?: string; // UUID, absent until the bit is persisted
  name: string;
  start_bit: number; // 0-based index of the single bit inside the option
}

export interface RxPayloadOption {
  id?: string; // UUID, absent until the option is persisted
  name: string;
  size: number; // size in bytes for this option
  bits: RxPayloadOptionBit[]; // empty when the option is not split into bits
}

export interface RxPayload {
  id?: string; // UUID, absent until the payload is persisted
  name: string;
  sequence: number;
  description?: string | null;
  type: RxPayloadType;
  size?: number | null; // size in bytes when type = INPUT
  options: RxPayloadOption[];
}

export interface RxCommand {
  id: string; // Database Primary Key (UUID)
  opcode: number; // Opcode byte (0-255, user-assigned)
  name: string;
  description?: string | null;
  tags?: string | null; // comma-separated, e.g. "work,hard"
}

export interface RxCommandWithPayloads extends RxCommand {
  payloads: RxPayload[];
}

export interface RxCommandCreatePayload {
  opcode: number;
  name: string;
  description?: string | null;
  tags?: string | null;
  payloads: RxPayload[];
}
