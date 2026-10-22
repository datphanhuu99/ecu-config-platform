import React from 'react';
import { Checkbox } from '../common/Checkbox';
import { toHexString } from '../../utils/hexUtils';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/ImportExportPage.module.scss';

const cx = classNames.bind(styles);

interface ChecklistItem {
  id: string;
  opcode: number;
  name: string;
}

interface Props {
  title: string;
  items: ChecklistItem[];
  selected: Set<string>;
  onChange: (next: Set<string>) => void;
  /** Grow to the parent's height and scroll inside, instead of the default 280px list. */
  fillHeight?: boolean;
}

export const CommandChecklist: React.FC<Props> = ({ title, items, selected, onChange, fillHeight = false }) => {
  const allSelected = items.length > 0 && items.every(item => selected.has(item.id));

  const toggleAll = () => {
    onChange(allSelected ? new Set() : new Set(items.map(item => item.id)));
  };

  const toggleOne = (id: string) => {
    const next = new Set(selected);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    onChange(next);
  };

  return (
    <div className={cx('checklist', { 'checklist-fill': fillHeight })}>
      <div className={cx('checklist-header')}>
        <span className={cx('checklist-title')}>{title}</span>
        <span className={cx('checklist-count')}>{selected.size}/{items.length}</span>
      </div>

      {items.length === 0 ? (
        <p className={cx('list-empty', 'italic')}>No commands yet.</p>
      ) : (
        <>
          <label className={cx('checklist-row', 'checklist-row-all')}>
            <Checkbox checked={allSelected} onChange={toggleAll} />
            <span>Select all</span>
          </label>
          <div className={cx('checklist-items')}>
            {items.map(item => (
              <label key={item.id} className={cx('checklist-row')}>
                <Checkbox checked={selected.has(item.id)} onChange={() => toggleOne(item.id)} />
                <span className={cx('checklist-opcode')}>0x{toHexString(item.opcode, 2)}</span>
                <span className={cx('checklist-name')}>{item.name}</span>
              </label>
            ))}
          </div>
        </>
      )}
    </div>
  );
};
