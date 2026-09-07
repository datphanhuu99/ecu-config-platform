export type PayloadType = 'SELECT' | 'INPUT';

export interface PayloadOption {
  id?: number;
  name: string;
  value: string; // decimal string, e.g. "1"
}

export interface Payload {
  id?: number;
  name: string;
  sequence: number;
  size: number;
  description?: string | null;
  type: PayloadType;
  value?: string | null; // default value when type = INPUT, decimal string
  options: PayloadOption[];
}

export interface TxCommand {
  id: number; // this IS the CMD code, user-assigned
  name: string;
  description?: string | null;
}

export interface TxCommandWithPayloads extends TxCommand {
  payloads: Payload[];
}

export interface TxCommandCreatePayload {
  id: number;
  name: string;
  description?: string | null;
  payloads: Payload[];
}
