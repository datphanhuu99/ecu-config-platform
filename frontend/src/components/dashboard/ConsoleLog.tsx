import React from 'react';
import { EcuLogEntry } from '../../types';
import { LogTerminal } from '../common/LogTerminal';
import { RawCommandComposer } from './RawCommandComposer';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/DashboardPage.module.scss';

const cx = classNames.bind(styles);

interface Props {
  logs: EcuLogEntry[];
  onClear: () => void;
}

/* Log chiếm hết chiều cao còn lại của tab, ô nhập neo ở đáy như khung chat. */
export const ConsoleLog: React.FC<Props> = ({ logs, onClear }) => (
  <div className={cx('console')}>
    <LogTerminal logs={logs} className={cx('console-terminal')} onClear={onClear} />
    <RawCommandComposer />
  </div>
);
