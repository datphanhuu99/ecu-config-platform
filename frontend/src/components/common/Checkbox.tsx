import React, { useEffect, useRef } from 'react';
import { Check, Minus } from 'lucide-react';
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
  /** Header "select all" khi chỉ một phần hàng đang được chọn. `indeterminate`
   * là DOM property, không phải attribute, nên phải set qua ref. */
  indeterminate?: boolean;
}

export const Checkbox: React.FC<CheckboxProps> = ({ checked, onChange, ariaLabel, indeterminate = false }) => {
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (inputRef.current) inputRef.current.indeterminate = indeterminate;
  }, [indeterminate]);

  return (
    <span className={cx('checkbox')}>
      <input
        ref={inputRef}
        type="checkbox"
        checked={checked}
        onChange={onChange}
        aria-label={ariaLabel}
        aria-checked={indeterminate ? 'mixed' : checked}
      />
      <span className={cx('checkbox-box', { indeterminate })} aria-hidden="true">
        {indeterminate ? <Minus size={12} strokeWidth={3.5} /> : <Check size={12} strokeWidth={3.5} />}
      </span>
    </span>
  );
};
