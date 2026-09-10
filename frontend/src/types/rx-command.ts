export type RxPayloadType = 'SELECT' | 'INPUT';

export interface RxPayloadOptionBit {
  id?: number;
  name: string;
  start_bit: number; // 0-based bit index inside the option
  length: number; // number of bits
}

export interface RxPayloadOption {
  id?: number;
  name: string;
  size: number; // size in bytes for this option
  bits: RxPayloadOptionBit[]; // empty when the option is not split into bits
}

export interface RxPayload {
  id?: number;
  name: string;
  sequence: number;
  description?: string | null;
  type: RxPayloadType;
  size?: number | null; // size in bytes when type = INPUT
  options: RxPayloadOption[];
}

export interface RxCommand {
  id: number; // this IS the CMD code, user-assigned
  name: string;
  description?: string | null;
}

export interface RxCommandWithPayloads extends RxCommand {
  payloads: RxPayload[];
}

export interface RxCommandCreatePayload {
  id: number;
  name: string;
  description?: string | null;
  payloads: RxPayload[];
}
