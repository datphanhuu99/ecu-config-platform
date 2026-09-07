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
