export const calculateCrc16 = (dataHex: string): number => {
  let crc = 0xFFFF;
  // Bỏ khoảng trắng và kiểm tra tính hợp lệ của Hex
  const cleanHex = dataHex.replace(/\s+/g, '');
  if (!cleanHex || cleanHex.length % 2 !== 0) return 0;

  const bytes = cleanHex.match(/.{1,2}/g)?.map(b => parseInt(b, 16)) || [];
  for (const byte of bytes) {
    crc ^= (byte << 8);
    for (let i = 0; i < 8; i++) {
      if ((crc & 0x8000) !== 0) {
        crc = ((crc << 1) ^ 0x1021) & 0xFFFF;
      } else {
        crc = (crc << 1) & 0xFFFF;
      }
    }
  }
  return crc;
};

export const toHexString = (num: number, padding: number): string => {
  if (isNaN(num)) return ''.padStart(padding, '0');
  return num.toString(16).toUpperCase().padStart(padding, '0');
};

export const maxValueForSize = (sizeBytes: number): number =>
  Math.pow(2, (sizeBytes > 0 ? sizeBytes : 1) * 8) - 1;

/** Mirrors RAW_COMMAND_MAX_BYTES in backend schemas/ecu.py. */
export const RAW_COMMAND_MAX_BYTES = 256;

export type RawCommandResult =
  | { ok: true; hex: string }
  | { ok: false; error: string };

/**
 * Smallest possible COBS(CMD + CRC16) frame, before the optional trailing
 * 0x00 delimiter, is 4 bytes: 1 COBS overhead byte + 1 CMD byte + 2 CRC
 * bytes. Nothing shorter can ever be a real frame, so short hex-looking
 * input (e.g. "ab", "dead", "cafe") is free text, not a frame typo — the
 * composer sends it as-is instead of routing it through COBS/CRC checks
 * that are guaranteed to reject it.
 */
const MIN_FRAME_HEX_CHARS = 8;

/**
 * Format check only for a typed wire frame; COBS/CRC are verified by the backend.
 * Accepts what people actually type for a byte dump — "A1 01 02",
 * "0xA1 0x01", "a10102" — and returns contiguous upper-case hex.
 */
export const parseRawCommandHex = (input: string): RawCommandResult => {
  const hex = input.replace(/0x/gi, '').replace(/[\s,]+/g, '').toUpperCase();

  if (!hex) return { ok: false, error: 'Enter a frame to send.' };
  if (!/^[0-9A-F]*$/.test(hex)) return { ok: false, error: 'Only hex characters 0-9 and A-F are allowed.' };
  if (hex.length % 2 !== 0) return { ok: false, error: 'Each byte needs exactly 2 hex characters.' };
  if (hex.length < MIN_FRAME_HEX_CHARS) {
    return { ok: false, error: 'Too short to be a COBS frame; it will be sent as free-style.' };
  }
  if (hex.length / 2 > RAW_COMMAND_MAX_BYTES) {
    return { ok: false, error: `Maximum ${RAW_COMMAND_MAX_BYTES} bytes.` };
  }
  return { ok: true, hex };
};
