import React from 'react';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/CmdConfigPage.module.scss';

const cx = classNames.bind(styles);

export const ReceivingCommandConfig: React.FC = () => {
  return (
    <div className={cx('card')}>
      <h2 className={cx('card-title')}>Receiving Command Configuration</h2>
      <p style={{ color: 'var(--muted)' }}>This feature will be implemented in the future.</p>
    </div>
  );
};
