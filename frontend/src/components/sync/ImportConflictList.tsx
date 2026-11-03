import React, { useState } from 'react';
import { AlertTriangle, ChevronDown, ChevronRight } from 'lucide-react';
import { Checkbox } from '../common/Checkbox';
import { toHexString } from '../../utils/hexUtils';
import { ImportFieldChange, ImportPayloadChange, ImportPreviewEntry } from '../../types';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/ImportExportPage.module.scss';

const cx = classNames.bind(styles);

interface Props {
  conflicts: ImportPreviewEntry[];
  createCount: number;
  overwriteIds: Set<string>;
  onChange: (next: Set<string>) => void;
}

const PAYLOAD_STATUS_LABEL: Record<ImportPayloadChange['status'], string> = {
  added: 'New payload',
  removed: 'Removed payload',
  modified: 'Changed payload',
};

/** `options` carries the raw nested list; every other field is already a scalar. */
const formatFieldValue = (field: string, value: unknown): string => {
  if (value === null || value === undefined) return '—';
  if (field === 'options' && Array.isArray(value)) {
    if (value.length === 0) return '(none)';
    return value
      .map(opt => {
        const o = opt as Record<string, unknown>;
        return 'value' in o ? `${o.name}=${o.value}` : String(o.name);
      })
      .join(', ');
  }
  return String(value);
};

const FieldDiffRow: React.FC<{ change: ImportFieldChange }> = ({ change }) => (
  <li>
    <span className={cx('conflict-detail-field')}>{change.field}</span>:{' '}
    <span className={cx('conflict-existing')}>{formatFieldValue(change.field, change.old)}</span>
    <span className={cx('conflict-arrow')}>→</span>
    {formatFieldValue(change.field, change.new)}
  </li>
);

/** Shown right after a package is checked: lets the user see exactly what changed and accept or skip each conflict before importing. */
export const ImportConflictList: React.FC<Props> = ({ conflicts, createCount, overwriteIds, onChange }) => {
  const [expandedIds, setExpandedIds] = useState<Set<string>>(new Set());

  const toggleOverwrite = (id: string) => {
    const next = new Set(overwriteIds);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    onChange(next);
  };

  const toggleExpanded = (id: string) => {
    const next = new Set(expandedIds);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    setExpandedIds(next);
  };

  if (conflicts.length === 0) {
    return (
      <p className={cx('muted-text', 'sync-hint')}>
        No conflicts found. {createCount} command{createCount === 1 ? '' : 's'} will be created.
      </p>
    );
  }

  return (
    <div className={cx('conflict-panel')}>
      <div className={cx('conflict-header')}>
        <AlertTriangle size={16} />
        <span>
          {conflicts.length} id{conflicts.length === 1 ? '' : 's'} already exist
          {createCount > 0 ? ` · ${createCount} new command${createCount === 1 ? '' : 's'}` : ''}.
          Click a row to see what changed. Check a row to overwrite it, otherwise it is skipped.
        </span>
      </div>

      <div className={cx('conflict-table-wrap')}>
        <table className={cx('conflict-table')}>
          <thead>
            <tr>
              <th className={cx('conflict-th-overwrite')}>Overwrite</th>
              <th>Kind</th>
              <th>Opcode</th>
              <th>Name</th>
            </tr>
          </thead>
          <tbody>
            {conflicts.map(entry => {
              const expanded = expandedIds.has(entry.id);
              const opcodeChanged = entry.existing_opcode !== null && entry.existing_opcode !== entry.opcode;
              const nameChanged = entry.existing_name !== null && entry.existing_name !== entry.name;
              const hasDetails = entry.field_changes.length > 0 || entry.payload_changes.length > 0;

              return (
                <React.Fragment key={entry.id}>
                  <tr
                    className={cx('conflict-table-row', { expandable: hasDetails })}
                    onClick={() => hasDetails && toggleExpanded(entry.id)}
                  >
                    <td onClick={e => e.stopPropagation()}>
                      <Checkbox
                        checked={overwriteIds.has(entry.id)}
                        onChange={() => toggleOverwrite(entry.id)}
                        ariaLabel={`Overwrite ${entry.existing_name}`}
                      />
                    </td>
                    <td className={cx('checklist-opcode')}>{entry.kind}</td>
                    <td className={cx('conflict-cell-mono')}>
                      {opcodeChanged && (
                        <>
                          <span className={cx('conflict-existing')}>0x{toHexString(entry.existing_opcode as number, 2)}</span>
                          <span className={cx('conflict-arrow')}>→</span>
                        </>
                      )}
                      0x{toHexString(entry.opcode, 2)}
                    </td>
                    <td>
                      <span className={cx('conflict-row-name')}>
                        {hasDetails && (expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />)}
                        {nameChanged && (
                          <>
                            <span className={cx('conflict-existing')}>{entry.existing_name}</span>
                            <span className={cx('conflict-arrow')}>→</span>
                          </>
                        )}
                        {entry.name}
                      </span>
                    </td>
                  </tr>

                  {expanded && hasDetails && (
                    <tr className={cx('conflict-detail-row')}>
                      <td colSpan={4}>
                        {entry.field_changes.length > 0 && (
                          <ul className={cx('conflict-detail-list')}>
                            {entry.field_changes.map(change => (
                              <FieldDiffRow key={change.field} change={change} />
                            ))}
                          </ul>
                        )}

                        {entry.payload_changes.length > 0 && (
                          <ul className={cx('conflict-detail-list')}>
                            {entry.payload_changes.map((change, idx) => (
                              <li key={idx}>
                                <span className={cx('conflict-payload-status', `status-${change.status}`)}>
                                  {PAYLOAD_STATUS_LABEL[change.status]}
                                </span>{' '}
                                {change.existing_name && (
                                  <>
                                    <span className={cx('conflict-existing')}>{change.existing_name}</span>
                                    <span className={cx('conflict-arrow')}>→</span>
                                  </>
                                )}
                                {change.name}
                                {change.fields.length > 0 && (
                                  <ul className={cx('conflict-detail-list', 'conflict-detail-nested')}>
                                    {change.fields.map(fieldChange => (
                                      <FieldDiffRow key={fieldChange.field} change={fieldChange} />
                                    ))}
                                  </ul>
                                )}
                              </li>
                            ))}
                          </ul>
                        )}
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
