import React from 'react';
import classNames from 'classnames/bind';
import styles from './Tooltip.module.scss';

const cx = classNames.bind(styles);

interface TooltipProps {
  content: string;
  children: React.ReactNode;
}

export const Tooltip: React.FC<TooltipProps> = ({ content, children }) => {
  return (
    <span className={cx('tooltip-wrap')} tabIndex={0}>
      {children}
      <span className={cx('tooltip-bubble')} role="tooltip">{content}</span>
    </span>
  );
};
