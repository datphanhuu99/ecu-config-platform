import React, { useEffect, useState } from 'react';
import { ArrowLeftRight, Check, Copy } from 'lucide-react';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/common/HexDecConverter.module.scss';

const cx = classNames.bind(styles);

type FieldKind = 'dec' | 'hex' | 'bin';

export interface HexDecConverterDialogProps {
  open: boolean;
  /** Pre-fills both fields when the dialog opens. */
  initialValue?: number;
  /** What's being converted, shown under the title (e.g. a field or command name). */
  label?: string;
  /** When given, an "Apply" button writes the decimal value back to the caller. */
  onApply?: (decimalValue: string) => void;
  onClose: () => void;
}

/** Writes text to the clipboard, falling back to the old execCommand trick
 *  where the async Clipboard API isn't available (e.g. an insecure origin). */
const copyText = async (text: string): Promise<boolean> => {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {
    // Fall through to the legacy path below.
  }
  try {
    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.style.position = 'fixed';
    textarea.style.opacity = '0';
    document.body.appendChild(textarea);
    textarea.select();
    const ok = document.execCommand('copy');
    document.body.removeChild(textarea);
    return ok;
  } catch {
    return false;
  }
};

/**
 * Standalone hex/decimal/binary converter, mounted once by HexDecConverterProvider
 * and opened from anywhere via useHexDecConverter(). Self-contained styling so it
 * doesn't depend on whichever page's CSS module triggered it.
 *
 * No size cap on either field: conversion runs through BigInt, not Number, so
 * it stays exact past Number.MAX_SAFE_INTEGER — this is a general-purpose
 * converter, not bound to the byte width of whatever field opened it.
 */
export const HexDecConverterDialog: React.FC<HexDecConverterDialogProps> = ({
  open,
  initialValue,
  label,
  onApply,
  onClose,
}) => {
  const [dec, setDec] = useState('');
  const [hex, setHex] = useState('');
  const [bin, setBin] = useState('');
  const [copied, setCopied] = useState<FieldKind | null>(null);

  // Re-seed every time the dialog opens, so each trigger starts from that
  // field's current value instead of whatever was left over from last time.
  useEffect(() => {
    if (!open) return;
    const seed = initialValue !== undefined && Number.isFinite(initialValue) ? initialValue : undefined;
    setDec(seed !== undefined ? String(seed) : '');
    setHex(seed !== undefined ? seed.toString(16).toUpperCase() : '');
    setBin(seed !== undefined ? seed.toString(2) : '');
    setCopied(null);
  }, [open, initialValue]);

  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  const handleDecChange = (raw: string) => {
    const cleaned = raw.replace(/[^0-9]/g, '');
    setDec(cleaned);
    setHex(cleaned === '' ? '' : BigInt(cleaned).toString(16).toUpperCase());
    setBin(cleaned === '' ? '' : BigInt(cleaned).toString(2));
  };

  const handleHexChange = (raw: string) => {
    const cleaned = raw.replace(/[^0-9a-fA-F]/g, '').toUpperCase();
    setHex(cleaned);
    setDec(cleaned === '' ? '' : BigInt(`0x${cleaned}`).toString());
    setBin(cleaned === '' ? '' : BigInt(`0x${cleaned}`).toString(2));
  };

  const handleBinChange = (raw: string) => {
    const cleaned = raw.replace(/[^01]/g, '');
    setBin(cleaned);
    setDec(cleaned === '' ? '' : BigInt(`0b${cleaned}`).toString());
    setHex(cleaned === '' ? '' : BigInt(`0b${cleaned}`).toString(16).toUpperCase());
  };

  const handleCopy = async (field: FieldKind) => {
    const text = field === 'dec' ? dec : field === 'hex' ? hex : bin;
    if (!text) return;
    if (await copyText(text)) {
      setCopied(field);
      window.setTimeout(() => setCopied(c => (c === field ? null : c)), 1200);
    }
  };

  const canApply = Boolean(onApply) && dec !== '';

  const handleApply = () => {
    if (!canApply) return;
    // Round-trip through BigInt so a leading-zero typo ("007") applies as "7".
    onApply!(BigInt(dec).toString());
    onClose();
  };

  return (
    <div className={cx('backdrop')} onClick={onClose}>
      <div className={cx('dialog')} onClick={e => e.stopPropagation()} role="dialog" aria-modal="true" aria-label="Hex / decimal converter">
        <div className={cx('header')}>
          <span className={cx('icon')}>
            <ArrowLeftRight size={18} />
          </span>
          <div>
            <h3 className={cx('title')}>Hex ⇄ Decimal</h3>
            {label && <p className={cx('subtitle')}>{label}</p>}
          </div>
        </div>

        <div className={cx('fields')}>
          <div className={cx('field')}>
            <label htmlFor="hexdec-decimal">Decimal</label>
            <div className={cx('input-group')}>
              <input
                id="hexdec-decimal"
                type="text"
                inputMode="numeric"
                className={cx('form-control', 'seg-first')}
                placeholder="0"
                value={dec}
                onChange={e => handleDecChange(e.target.value)}
                autoFocus
              />
              <button
                type="button"
                className={cx('copy-btn', { copied: copied === 'dec' })}
                onClick={() => handleCopy('dec')}
                disabled={!dec}
                title="Copy decimal value"
                aria-label="Copy decimal value"
              >
                {copied === 'dec' ? <Check size={14} /> : <Copy size={14} />}
              </button>
            </div>
          </div>
          <div className={cx('field')}>
            <label htmlFor="hexdec-hex">Hex</label>
            <div className={cx('input-group')}>
              <span className={cx('hex-prefix')}>0x</span>
              <input
                id="hexdec-hex"
                type="text"
                className={cx('form-control', 'hex-input')}
                placeholder="0"
                value={hex}
                onChange={e => handleHexChange(e.target.value)}
              />
              <button
                type="button"
                className={cx('copy-btn', { copied: copied === 'hex' })}
                onClick={() => handleCopy('hex')}
                disabled={!hex}
                title="Copy hex value"
                aria-label="Copy hex value"
              >
                {copied === 'hex' ? <Check size={14} /> : <Copy size={14} />}
              </button>
            </div>
          </div>
          <div className={cx('field')}>
            <label htmlFor="hexdec-binary">Binary</label>
            <div className={cx('input-group')}>
              <span className={cx('hex-prefix')}>0b</span>
              <input
                id="hexdec-binary"
                type="text"
                inputMode="numeric"
                className={cx('form-control', 'hex-input')}
                placeholder="0"
                value={bin}
                onChange={e => handleBinChange(e.target.value)}
              />
              <button
                type="button"
                className={cx('copy-btn', { copied: copied === 'bin' })}
                onClick={() => handleCopy('bin')}
                disabled={!bin}
                title="Copy binary value"
                aria-label="Copy binary value"
              >
                {copied === 'bin' ? <Check size={14} /> : <Copy size={14} />}
              </button>
            </div>
          </div>
        </div>

        <div className={cx('actions')}>
          <button className={cx('btn', 'btn-cancel')} onClick={onClose}>
            Close
          </button>
          {onApply && (
            <button className={cx('btn', 'btn-confirm')} onClick={handleApply} disabled={!canApply}>
              Apply
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
