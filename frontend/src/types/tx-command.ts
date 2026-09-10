export type TxPayloadType = 'SELECT' | 'INPUT';

export interface TxPayloadOption {
  id?: number;
  name: string;
  value: string; // decimal string, e.g. "1"
}

export interface TxPayload {
  id?: number;
  name: string;
  sequence: number;
  size: number;
  description?: string | null;
  type: TxPayloadType;
  value?: string | null; // default value when type = INPUT, decimal string
  options: TxPayloadOption[];
}

export interface TxCommand {
  id: number; // Database Primary Key (auto-increment)
  opcode: number; // Opcode byte (0-255, user-assigned)
  name: string;
  description?: string | null;
}

export interface TxCommandWithPayloads extends TxCommand {
  payloads: TxPayload[];
}

export interface TxCommandCreatePayload {
  opcode: number;
  name: string;
  description?: string | null;
  payloads: TxPayload[];
}
