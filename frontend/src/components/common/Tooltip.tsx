import React, { useState, useRef, useCallback } from 'react';
import { createPortal } from 'react-dom';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/common/Tooltip.module.scss';

const cx = classNames.bind(styles);

const GAP = 8;

interface TooltipProps {
  content: string;
  children: React.ReactNode;
}

type Coords = { top: number; left: number; below: boolean };

/**
 * Renders the bubble into a portal with fixed positioning rather than
 * absolutely inside the trigger: payload rows live in scroll containers
 * (overflow-y: auto), which would clip an in-flow tooltip.
 */
export const Tooltip: React.FC<TooltipProps> = ({ content, children }) => {
  const triggerRef = useRef<HTMLSpanElement>(null);
  const [coords, setCoords] = useState<Coords | null>(null);

  const show = useCallback(() => {
    const el = triggerRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    // Flip below when there isn't room above the trigger.
    const below = rect.top < 80;
    setCoords({
      top: below ? rect.bottom + GAP : rect.top - GAP,
      left: rect.left + rect.width / 2,
      below,
    });
  }, []);

  const hide = useCallback(() => setCoords(null), []);

  return (
    <>
      <span
        ref={triggerRef}
        className={cx('tooltip-wrap')}
        tabIndex={0}
        onMouseEnter={show}
        onMouseLeave={hide}
        onFocus={show}
        onBlur={hide}
      >
        {children}
      </span>
      {coords && createPortal(
        <span
          className={cx('tooltip-bubble', { below: coords.below })}
          role="tooltip"
          style={{ top: coords.top, left: coords.left }}
        >
          {content}
        </span>,
        document.body
      )}
    </>
  );
};
