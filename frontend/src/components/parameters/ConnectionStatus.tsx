import React from 'react';
import { Activity } from 'lucide-react';
import { EcuStatusData } from '../../types';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/ParametersPage.module.scss';

const cx = classNames.bind(styles);

const EMPTY_VALUE = '—';

interface Props {
  status: EcuStatusData | null;
}

export const ConnectionStatus: React.FC<Props> = ({ status }) => {
  const facts: { label: string; value: string }[] = [
    { label: 'Active port', value: status?.port ?? EMPTY_VALUE },
    { label: 'Baudrate', value: status?.baudrate ? `${status.baudrate} bps` : EMPTY_VALUE },
    {
      label: 'Last updated',
      value: status ? new Date(status.last_updated).toLocaleTimeString() : EMPTY_VALUE,
    },
  ];

  return (
    <div className={cx('card')}>
      <h2 className={cx('card-title')}><Activity size={20} /> Connection Status</h2>

      <div className={cx('status-container')}>
        <div className={cx('status-pill', status?.connected ? 'status-connected' : 'status-disconnected')}>
          <div className={cx('pulse-dot')}></div>
          {status?.connected ? 'CONNECTED' : 'DISCONNECTED'}
        </div>
      </div>

      <div className={cx('status-facts')}>
        {facts.map(fact => (
          <div key={fact.label} className={cx('status-fact')}>
            <span className={cx('status-fact-label')}>{fact.label}</span>
            <span className={cx('status-fact-value')}>{fact.value}</span>
          </div>
        ))}
      </div>
    </div>
  );
};
