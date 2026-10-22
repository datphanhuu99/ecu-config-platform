import React from 'react';
import { ArrowLeftRight } from 'lucide-react';
import { useHexDecConverter } from '../../contexts/HexDecConverterContext';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/common/HexDecConverter.module.scss';

const cx = classNames.bind(styles);

interface HexDecTriggerButtonProps {
  /** Current decimal value to pre-fill the converter with, if any. */
  value?: number;
  /** What's being converted, shown in the dialog. */
  label?: string;
  /** When given, the dialog can write its converted value back here. */
  onApply?: (decimalValue: string) => void;
  title?: string;
}

/** Small inline icon that opens the shared hex/dec converter dialog. */
export const HexDecTriggerButton: React.FC<HexDecTriggerButtonProps> = ({
  value,
  label,
  onApply,
  title = 'Open hex / decimal converter',
}) => {
  const { open } = useHexDecConverter();

  return (
    <button
      type="button"
      className={cx('trigger-btn')}
      onClick={e => { e.stopPropagation(); open({ initialValue: value, label, onApply }); }}
      title={title}
      aria-label={title}
    >
      <ArrowLeftRight size={12} />
    </button>
  );
};
