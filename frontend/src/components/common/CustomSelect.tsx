import React, { useEffect, useRef, useState } from 'react';
import { ChevronDown } from 'lucide-react';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/common/CustomSelect.module.scss';

const cx = classNames.bind(styles);

export interface CustomSelectOption {
  label: string;
  value: string;
}

interface CustomSelectProps {
  value: string;
  onChange: (value: string) => void;
  options: CustomSelectOption[];
  placeholder?: string;
  disabled?: boolean;
}

export const CustomSelect: React.FC<CustomSelectProps> = ({ value, onChange, options, placeholder = 'Select...', disabled = false }) => {
  const [open, setOpen] = useState(false);
  const wrapperRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (wrapperRef.current && !wrapperRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  useEffect(() => {
    if (disabled) setOpen(false);
  }, [disabled]);

  const selected = options.find(o => o.value === value);

  return (
    <div className={cx('wrapper')} ref={wrapperRef}>
      <div className={cx('trigger', { open, disabled })} onClick={() => { if (!disabled) setOpen(o => !o); }}>
        <span className={cx('triggerText')}>{selected ? selected.label : placeholder}</span>
        <ChevronDown size={16} className={cx('chevron', { open })} />
      </div>
      {open && !disabled && (
        <ul className={cx('options')}>
          {options.length === 0 && <li className={cx('empty')}>No options</li>}
          {options.map((opt, index) => (
            <li
              key={`${opt.value}-${index}`}
              className={cx('option', { selected: opt.value === value })}
              onClick={() => { onChange(opt.value); setOpen(false); }}
            >
              {opt.label}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};
