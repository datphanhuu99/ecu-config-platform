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

export type ImportPreviewAction = 'create' | 'conflict';

export interface ImportFieldChange {
  field: string;
  old: unknown;
  new: unknown;
}

export type ImportPayloadChangeStatus = 'added' | 'removed' | 'modified';

export interface ImportPayloadChange {
  status: ImportPayloadChangeStatus;
  name: string;
  existing_name: string | null;
  fields: ImportFieldChange[];
}

export interface ImportPreviewEntry {
  kind: ImportEntryKind;
  action: ImportPreviewAction;
  id: string;
  opcode: number;
  name: string;
  existing_name: string | null;
  existing_opcode: number | null;
  field_changes: ImportFieldChange[];
  payload_changes: ImportPayloadChange[];
}

export interface ImportPreviewResponse {
  entries: ImportPreviewEntry[];
}
