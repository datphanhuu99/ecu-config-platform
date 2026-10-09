import React from 'react';
import { Check } from 'lucide-react';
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
}

/* Ô tick tự vẽ. Input thật vẫn nằm đó nhưng trong suốt và phủ kín ô, nên
   vẫn nhận được click, phím Space và focus bàn phím như checkbox gốc —
   phần nhìn thấy là <span> bên cạnh, style qua `input:checked + span`.
   Không dùng ::after trên chính input: input là replaced element, hỗ trợ
   pseudo-element không đồng nhất giữa các trình duyệt. */
interface CheckboxProps {
  checked: boolean;
  onChange: () => void;
}

const Checkbox: React.FC<CheckboxProps> = ({ checked, onChange }) => (
  <span className={cx('checkbox')}>
    <input type="checkbox" checked={checked} onChange={onChange} />
    <span className={cx('checkbox-box')} aria-hidden="true">
      <Check size={12} strokeWidth={3.5} />
    </span>
  </span>
);

export const CommandChecklist: React.FC<Props> = ({ title, items, selected, onChange }) => {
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
    <div className={cx('checklist')}>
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
