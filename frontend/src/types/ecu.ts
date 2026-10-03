/**
 * What the backend attaches to every frame it logs (ParsedDataEnvelope in
 * schemas/ecu.py). `success: false` means the frame arrived but could not be
 * decoded — bad CRC, unknown opcode or a length that does not match the RX
 * schema — and `message` says which.
 */
export interface ParsedFrameData {
  success: boolean;
  /** Command label already carrying the opcode, e.g. "RX_ENGINE_STATE (0xA1)". */
  command?: string | null;
  /** Decoded payload keyed by field name; SELECT fields nest one level per bit group. */
  data?: Record<string, unknown> | null;
  message?: string | null;
  /** Opcode + length + payload, before COBS encoding. */
  raw_cmd_hex?: string | null;
}

export interface EcuLogEntry {
  /** Unique UUID to prevent cross-restart deduplication collisions on the client. */
  id: string;
  direction: 'TX' | 'RX';
  /** The COBS-encoded frame as it went over the wire. */
  raw_frame_hex: string;
  /** A plain string only in legacy entries — the backend contract still allows it. */
  parsed_data?: ParsedFrameData | string | null;
  timestamp: string;
}

export interface EcuStatusData {
  connected: boolean;
  port: string | null;
  baudrate: number | null;
  error_count: number;
  last_updated: string;
}
