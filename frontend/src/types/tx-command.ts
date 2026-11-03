export type TxPayloadType = 'SELECT' | 'INPUT';

export interface TxPayloadOption {
  id?: string; // UUID, absent until the option is persisted
  name: string;
  value: string; // decimal string, e.g. "1"
}

export interface TxPayload {
  id?: string; // UUID, absent until the payload is persisted
  name: string;
  sequence: number;
  size: number;
  description?: string | null;
  type: TxPayloadType;
  value?: string | null; // default value when type = INPUT, decimal string
  options: TxPayloadOption[];
}

export interface TxCommand {
  id: string; // Database Primary Key (UUID)
  opcode: number; // Opcode byte (0-255, user-assigned)
  name: string;
  description?: string | null;
  tags?: string | null; // comma-separated, e.g. "work,hard"
}

export interface TxCommandWithPayloads extends TxCommand {
  payloads: TxPayload[];
}

export interface TxCommandCreatePayload {
  opcode: number;
  name: string;
  description?: string | null;
  tags?: string | null;
  payloads: TxPayload[];
}
