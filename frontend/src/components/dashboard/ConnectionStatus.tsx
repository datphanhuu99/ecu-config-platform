import React, { useState } from 'react';
import { Play, Square, Activity } from 'lucide-react';
import { EcuStatusData } from '../../types';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/DashboardPage.module.scss';

const cx = classNames.bind(styles);

const BAUD_RATES: number[] = [9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600];

interface Props {
  status: EcuStatusData | null;
  onConnect: (port: string, baudrate: number) => Promise<void>;
  onDisconnect: () => Promise<void>;
}

export const ConnectionStatus: React.FC<Props> = ({ status, onConnect, onDisconnect }) => {
  const [port, setPort] = useState('COM3');
  const [baudrate, setBaudrate] = useState(115200);

  return (
    <div className={cx('card')}>
      <h2 className={cx('card-title')}><Activity size={20} /> Connection Status</h2>
      
      <div className={cx('status-container')}>
          <div className={cx('status-pill', status?.connected ? 'status-connected' : 'status-disconnected')}>
            <div className={cx('pulse-dot')}></div>
            {status?.connected ? 'CONNECTED' : 'DISCONNECTED'}
          </div>
          {status?.connected && <span className={cx('status-port-info')}>{status.port} @ {status.baudrate} bps</span>}
      </div>

      <div className={cx('form-group')}>
          <label>Port</label>
          <input type="text" className={cx('form-control')} value={port} onChange={e => setPort(e.target.value)} disabled={status?.connected} />
      </div>
      <div className={cx('form-group')}>
          <label>Baudrate</label>
          <select className={cx('form-control')} value={baudrate} onChange={e => setBaudrate(Number(e.target.value))} disabled={status?.connected}>
            {BAUD_RATES.map(rate => (
              <option key={rate} value={rate}>{rate} bps</option>
            ))}
          </select>
      </div>
      
      <div className={cx('connect-actions')}>
        {!status?.connected ? (
          <button className={cx('btn', 'btn-primary', 'btn-full')} onClick={() => onConnect(port, baudrate)}>
            <Play size={18} /> Connect
          </button>
        ) : (
          <button className={cx('btn', 'btn-secondary', 'btn-full', 'btn-disconnect')} onClick={onDisconnect}>
            <Square size={18} /> Disconnect
          </button>
        )}
      </div>
    </div>
  );
};
