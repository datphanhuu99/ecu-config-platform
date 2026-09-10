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
