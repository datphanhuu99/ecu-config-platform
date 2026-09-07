import React, { useState } from 'react';
import { Trash2, Plus, ChevronDown, Binary } from 'lucide-react';
import { NumberStepper } from '../common/NumberStepper';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/CmdConfigPage.module.scss';

const cx = classNames.bind(styles);

export type RxBitForm = { id?: number; name: string; length: string };
export type RxOptionForm = { id?: number; name: string; size: string; bitMode: boolean; bits: RxBitForm[] };

const BITS_PER_BYTE = 8;

export const bitCapacityOf = (size: string): number => {
  const bytes = parseInt(size, 10);
  return Number.isInteger(bytes) && bytes > 0 ? bytes * BITS_PER_BYTE : 0;
};

export const lengthOf = (bit: RxBitForm): number => {
  const length = parseInt(bit.length, 10);
  return Number.isInteger(length) && length >= 1 ? length : 0;
};

/** Start bit of each row, derived from the order of the array: bits are packed back to back from bit 0. */
export const startBitsOf = (bits: RxBitForm[]): number[] => {
  let next = 0;
  return bits.map(b => {
    const start = next;
    next += lengthOf(b);
    return start;
  });
};

const bitRangeLabel = (start: number, length: number): string => {
  if (length === 0) return '—';
  return length === 1 ? `bit ${start}` : `bit ${start}-${start + length - 1}`;
};

interface RxPayloadOptionRowProps {
  option: RxOptionForm;
  onChange: (patch: Partial<RxOptionForm>) => void;
  onRemove: () => void;
}

export const RxPayloadOptionRow: React.FC<RxPayloadOptionRowProps> = ({ option, onChange, onRemove }) => {
  const [bitsCollapsed, setBitsCollapsed] = useState(false);

  const capacity = bitCapacityOf(option.size);
  const starts = startBitsOf(option.bits);
  const usedBits = option.bits.reduce((acc, b) => acc + lengthOf(b), 0);

  const isBitInvalid = (index: number): boolean => {
    const length = lengthOf(option.bits[index]);
    if (length === 0) return true;
    return starts[index] + length > capacity;
  };

  const hasBitError = option.bits.some((_, i) => isBitInvalid(i));

  const handleToggleBitMode = (enabled: boolean) => {
    if (enabled && option.bits.length === 0) {
      onChange({ bitMode: true, bits: [{ name: '', length: '1' }] });
    } else {
      onChange({ bitMode: enabled });
    }
  };

  const handleAddBit = () => {
    onChange({ bits: [...option.bits, { name: '', length: '1' }] });
  };

  const handleRemoveBit = (bitIndex: number) => {
    const bits = [...option.bits];
    bits.splice(bitIndex, 1);
    onChange({ bits });
  };

  const handleBitChange = (bitIndex: number, patch: Partial<RxBitForm>) => {
    const bits = [...option.bits];
    bits[bitIndex] = { ...bits[bitIndex], ...patch };
    onChange({ bits });
  };

  return (
    <div>
      <div className={cx('option-subrow')}>
        <div className={cx('form-group', 'form-col')}>
          <label>Option Name</label>
          <input
            type="text"
            className={cx('form-control')}
            placeholder="HEADER"
            value={option.name}
            onChange={e => onChange({ name: e.target.value })}
          />
        </div>
        <div className={cx('form-group', 'form-col')} style={{ maxWidth: '160px' }}>
          <label>Size (bytes)</label>
          <NumberStepper value={option.size} onChange={v => onChange({ size: v })} min={1} />
        </div>
        <button
          className={cx('btn', 'btn-secondary', 'bit-toggle-btn', { active: option.bitMode })}
          onClick={() => handleToggleBitMode(!option.bitMode)}
          aria-pressed={option.bitMode}
          title="Split this option into bit fields"
        >
          <Binary size={16} /> Bits
        </button>
        <button
          className={cx('btn', 'btn-secondary', 'btn-delete', 'option-delete-btn')}
          onClick={onRemove}
          title="Remove option"
        >
          <Trash2 size={16} />
        </button>
      </div>

      {option.bitMode && (
        <div className={cx('bit-panel')}>
          <div className={cx('bit-panel-header')} onClick={() => setBitsCollapsed(c => !c)}>
            <ChevronDown size={16} className={cx('field-collapse-chevron', { collapsed: bitsCollapsed })} />
            <span className={cx('bit-panel-title')}>Bit fields</span>
            <span className={cx('bit-usage', { over: hasBitError })}>{usedBits}/{capacity} bits</span>
          </div>

          <div className={cx('bit-panel-body', { collapsed: bitsCollapsed })}>
            {option.bits.map((b, bi) => (
              <div key={bi} className={cx('bit-subrow', { invalid: isBitInvalid(bi) })}>
                <div className={cx('form-group', 'form-col')}>
                  <label>Bit Name</label>
                  <input
                    type="text"
                    className={cx('form-control')}
                    placeholder="ENABLE"
                    value={b.name}
                    onChange={e => handleBitChange(bi, { name: e.target.value })}
                  />
                </div>
                <div className={cx('form-group', 'form-col')} style={{ maxWidth: '130px' }}>
                  <label>Length</label>
                  <NumberStepper value={b.length} onChange={v => handleBitChange(bi, { length: v })} min={1} max={capacity} />
                </div>
                <div className={cx('form-group', 'form-col')} style={{ maxWidth: '110px' }}>
                  <label>Position</label>
                  <span className={cx('bit-range')}>{bitRangeLabel(starts[bi], lengthOf(b))}</span>
                </div>
                <button
                  className={cx('btn', 'btn-secondary', 'btn-delete', 'option-delete-btn')}
                  onClick={() => handleRemoveBit(bi)}
                  title="Remove bit field"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            ))}
            <button className={cx('btn', 'btn-dashed', 'btn-add-option')} onClick={handleAddBit}>
              <Plus size={14} /> Add Bit
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
