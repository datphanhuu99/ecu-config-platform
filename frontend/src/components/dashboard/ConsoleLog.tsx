import React from 'react';
import { Terminal } from 'lucide-react';
import { CommunicationLog } from '../../types';
import { toHexString } from '../../utils/hexUtils';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/DashboardPage.module.scss';

const cx = classNames.bind(styles);

interface Props {
  logs: CommunicationLog[];
}

export const ConsoleLog: React.FC<Props> = ({ logs }) => {
  return (
    <div className={cx('card')}>
      <h2 className={cx('card-title')}><Terminal size={20} /> Console log</h2>
      <div className={cx('log-terminal')}>
        {logs.map(log => (
          <div key={log.id} className={cx('log-entry')}>
            <span className={cx('log-time')}>[{new Date(log.timestamp).toLocaleTimeString()}]</span>{' '}
            <span className={cx('log-dir', `log-${log.direction.toLowerCase()}`)}>{log.direction}</span>{' '}
            <span>CMD: 0x{toHexString(log.command_id, 2)}</span>{' '}
            <span className={cx('log-data')}>{log.raw_bytes}</span>
          </div>
        ))}
        {logs.length === 0 && <div className={cx('no-logs')}>No logs available...</div>}
      </div>
    </div>
  );
};
