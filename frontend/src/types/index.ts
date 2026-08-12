export interface CommunicationLog {
  id: number;
  direction: 'TX' | 'RX';
  command_id: number;
  raw_bytes: string;
  parsed_data: string | null;
  timestamp: string;
}

export interface EcuStatusData {
  connected: boolean;
  port: string | null;
  baudrate: number | null;
  error_count: number;
  last_updated: string;
}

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

export interface MockSettingsPayload {
  use_mock?: boolean;
  mock_delay_ms?: number;
  mock_error_rate?: number;
  [key: string]: unknown;
}
