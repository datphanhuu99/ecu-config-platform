import React from 'react';
import { Terminal } from 'lucide-react';
import { EcuLogEntry } from '../../types';
import { LogTerminal } from '../common/LogTerminal';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/common/LogTerminal.module.scss';

const cx = classNames.bind(styles);

interface Props {
  logs: EcuLogEntry[];
}

export const ConsoleLog: React.FC<Props> = ({ logs }) => {
  return (
    <div className={cx('card')}>
      <h2 className={cx('card-title')}><Terminal size={20} /> Console log</h2>
      <LogTerminal logs={logs} />
    </div>
  );
};
