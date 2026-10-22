import React from 'react';
import { Check } from 'lucide-react';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/common/Checkbox.module.scss';

const cx = classNames.bind(styles);

/* Ô tick tự vẽ. Input thật vẫn nằm đó nhưng trong suốt và phủ kín ô, nên
   vẫn nhận được click, phím Space và focus bàn phím như checkbox gốc —
   phần nhìn thấy là <span> bên cạnh, style qua `input:checked + span`.
   Không dùng ::after trên chính input: input là replaced element, hỗ trợ
   pseudo-element không đồng nhất giữa các trình duyệt. */
interface CheckboxProps {
  checked: boolean;
  onChange: () => void;
  /** Cần khi checkbox không nằm trong <label> có chữ. */
  ariaLabel?: string;
}

export const Checkbox: React.FC<CheckboxProps> = ({ checked, onChange, ariaLabel }) => (
  <span className={cx('checkbox')}>
    <input type="checkbox" checked={checked} onChange={onChange} aria-label={ariaLabel} />
    <span className={cx('checkbox-box')} aria-hidden="true">
      <Check size={12} strokeWidth={3.5} />
    </span>
  </span>
);
