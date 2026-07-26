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

export interface CustomCommand {
  id: number;
  name: string;
  cmd: number;
  data_hex: string;
  payload: Record<string, any>;
  length: number;
  crc: number;
  description?: string;
  created_at: string;
}

export interface CreateCommandPayload {
  name: string;
  cmd: number;
  payload: Record<string, any>;
  description?: string;
}

export interface MockSettingsPayload {
  use_mock?: boolean;
  mock_delay_ms?: number;
  mock_error_rate?: number;
  [key: string]: unknown;
}
