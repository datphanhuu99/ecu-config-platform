import React from 'react';
import { Minus, Plus } from 'lucide-react';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/common/NumberStepper.module.scss';

const cx = classNames.bind(styles);

interface NumberStepperProps {
  value: string;
  onChange: (value: string) => void;
  min?: number;
  max?: number;
}

export const NumberStepper: React.FC<NumberStepperProps> = ({ value, onChange, min, max }) => {
  const clamp = (n: number) => {
    let result = n;
    if (min !== undefined) result = Math.max(min, result);
    if (max !== undefined) result = Math.min(max, result);
    return result;
  };

  const currentOrFloor = () => {
    const parsed = parseInt(value, 10);
    return Number.isNaN(parsed) ? (min ?? 0) : parsed;
  };

  const handleDecrement = () => onChange(String(clamp(currentOrFloor() - 1)));
  const handleIncrement = () => onChange(String(clamp(currentOrFloor() + 1)));

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    onChange(e.target.value.replace(/[^0-9]/g, ''));
  };

  const numeric = parseInt(value, 10);
  const atMin = min !== undefined && !Number.isNaN(numeric) && numeric <= min;
  const atMax = max !== undefined && !Number.isNaN(numeric) && numeric >= max;

  return (
    <div className={cx('stepper')}>
      <button type="button" className={cx('stepBtn')} onClick={handleDecrement} disabled={atMin} title="Decrease">
        <Minus size={16} />
      </button>
      <input
        type="text"
        inputMode="numeric"
        className={cx('stepValue')}
        value={value}
        onChange={handleInputChange}
      />
      <button type="button" className={cx('stepBtn')} onClick={handleIncrement} disabled={atMax} title="Increase">
        <Plus size={16} />
      </button>
    </div>
  );
};
