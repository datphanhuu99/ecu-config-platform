import React from 'react';
import { SlidersHorizontal } from 'lucide-react';
import classNames from 'classnames/bind';
import styles from '../assets/styles/CmdConfigPage.module.scss';

const cx = classNames.bind(styles);

export const ParametersPage: React.FC = () => {
  return (
    <div className={cx('card')}>
      <h2 className={cx('card-title')}><SlidersHorizontal size={20} /> Parameters</h2>
      <p style={{ color: 'var(--muted)' }}>This feature will be implemented in the future.</p>
    </div>
  );
};
