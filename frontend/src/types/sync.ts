export type ImportEntryKind = 'TX' | 'RX';
export type ImportEntryAction = 'created' | 'updated';

export interface ImportEntry {
  kind: ImportEntryKind;
  action: ImportEntryAction;
  id: string;
  opcode: number;
  name: string;
}

export interface ImportResponse {
  success: boolean;
  message: string;
  imported_at: string;
  entries: ImportEntry[];
}
