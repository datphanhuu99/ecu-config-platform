import React, { useEffect } from 'react';
import { AlertTriangle } from 'lucide-react';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/common/ConfirmDialog.module.scss';

const cx = classNames.bind(styles);

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  message?: string;
  confirmLabel?: string;
  cancelLabel?: string;
  danger?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export const ConfirmDialog: React.FC<ConfirmDialogProps> = ({
  open,
  title,
  message,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  danger = false,
  onConfirm,
  onCancel,
}) => {
  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onCancel();
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [open, onCancel]);

  if (!open) return null;

  return (
    <div className={cx('backdrop')} onClick={onCancel}>
      <div className={cx('dialog')} onClick={e => e.stopPropagation()} role="dialog" aria-modal="true">
        <div className={cx('header')}>
          <span className={cx('icon', { danger })}>
            <AlertTriangle size={18} />
          </span>
          <h3 className={cx('title')}>{title}</h3>
        </div>

        {message && <p className={cx('message')}>{message}</p>}

        <div className={cx('actions')}>
          <button className={cx('btn', 'btn-cancel')} onClick={onCancel}>
            {cancelLabel}
          </button>
          <button className={cx('btn', 'btn-confirm', { danger })} onClick={onConfirm} autoFocus>
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
};
