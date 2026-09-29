/**
 * Opcode rules shared by the TX and RX command screens: the column is an integer
 * in the database, so both forms take a plain decimal number and neither accepts
 * hex — the hex form only shows up when a frame is displayed.
 */

/** CMD opcode occupies exactly 1 byte in the UART frame. */
export const MAX_OPCODE = 255;

const DECIMAL_RE = /^[0-9]+$/;

export const normalizeOpcode = (raw: string): string => raw.replace(/\s+/g, '');

export const isValidOpcode = (raw: string): boolean => {
  const code = normalizeOpcode(raw);
  return code !== '' && DECIMAL_RE.test(code) && parseInt(code, 10) <= MAX_OPCODE;
};

export const INVALID_OPCODE_MESSAGE = `Invalid Opcode (must be a decimal number between 0 and ${MAX_OPCODE}).`;
