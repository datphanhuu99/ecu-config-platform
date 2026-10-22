import React from 'react';
import { Trash2 } from 'lucide-react';
import { HexDecTriggerButton } from '../common/HexDecTriggerButton';
import type { OptionForm } from '../../validations/txCommand';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/CmdConfigPage.module.scss';

const cx = classNames.bind(styles);

// Derived from the Zod schema (validations/txCommand.ts) so shape and validation
// can't drift; re-exported here because callers already import it from this file.
export type { OptionForm };

interface PayloadOptionRowProps {
  option: OptionForm;
  maxValue?: number;
  onChange: (patch: Partial<OptionForm>) => void;
  onRemove: () => void;
}

export const PayloadOptionRow: React.FC<PayloadOptionRowProps> = ({ option, onChange, onRemove }) => {
  return (
    <div className={cx('option-subrow')}>
      <div className={cx('form-group', 'form-col')}>
        <label>Option Name</label>
        <input
          type="text"
          className={cx('form-control')}
          placeholder="SET"
          value={option.name}
          onChange={e => onChange({ name: e.target.value })}
        />
      </div>
      <div className={cx('form-group', 'form-col')}>
        <div className={cx('label-row')}>
          <label>Value</label>
          <HexDecTriggerButton
            value={option.value ? parseInt(option.value, 10) : undefined}
            label={option.name || 'Option value'}
            onApply={v => onChange({ value: v })}
          />
        </div>
        <input
          type="text"
          className={cx('form-control')}
          placeholder="0"
          value={option.value}
          onChange={e => onChange({ value: e.target.value.replace(/[^0-9]/g, '') })}
        />
      </div>
      <button
        className={cx('btn', 'btn-secondary', 'btn-delete', 'option-delete-btn')}
        onClick={onRemove}
        title="Remove option"
      >
        <Trash2 size={16} />
      </button>
    </div>
  );
};
