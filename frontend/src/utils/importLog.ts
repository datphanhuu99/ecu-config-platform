import { ImportEntry, ImportResponse } from '../types';
import { toHexString } from './hexUtils';

const pad = (s: string, len: number): string => (s.length >= len ? s : s + ' '.repeat(len - s.length));

const renderGroup = (title: string, items: ImportEntry[]): string[] => {
  const lines = [`${title} (${items.length})`];
  if (items.length === 0) {
    lines.push('  (none)');
  } else {
    items.forEach(e => {
      lines.push(`  ${pad(e.action, 8)} 0x${toHexString(e.opcode, 2)}  ${pad(e.name, 24)} ${e.id}`);
    });
  }
  return lines;
};

/** Plain-text log of what one import wrote, for the frontend to hand the user as a downloadable file. */
export const buildImportLogText = (sourceFileName: string, res: ImportResponse): string => {
  const tx = res.entries.filter(e => e.kind === 'TX');
  const rx = res.entries.filter(e => e.kind === 'RX');
  const created = res.entries.filter(e => e.action === 'created').length;
  const updated = res.entries.filter(e => e.action === 'updated').length;

  return [
    'ECU Configurator — Import log',
    `Source file : ${sourceFileName}`,
    `Imported at : ${res.imported_at}`,
    '',
    ...renderGroup('TX commands', tx),
    '',
    ...renderGroup('RX commands', rx),
    '',
    `Total: ${res.entries.length} written (${created} created, ${updated} updated)`,
  ].join('\n');
};

/** `imported_at` is an ISO timestamp; turn it into a filesystem-safe filename. */
export const importLogFileName = (importedAt: string): string =>
  `commands_import_${importedAt.replace(/[:.]/g, '-')}.log`;
