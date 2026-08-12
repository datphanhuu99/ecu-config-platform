import React, { useState, useEffect } from 'react';
import { toast } from 'react-toastify';
import { ecuApi } from '../api/ecuApi';
import { EcuStatusData, CommunicationLog } from '../types';
import { ConsoleLog } from '../components/dashboard/ConsoleLog';
import { ConnectionStatus } from '../components/dashboard/ConnectionStatus';
import { getErrorMessage } from '../utils/errorUtils';
import classNames from 'classnames/bind';
import styles from '../assets/styles/DashboardPage.module.scss';

const cx = classNames.bind(styles);

export const DashboardPage: React.FC = () => {
  const [status, setStatus] = useState<EcuStatusData | null>(null);
  const [logs, setLogs] = useState<CommunicationLog[]>([]);

  const fetchStatus = async () => {
    try {
      const res = await ecuApi.getStatus();
      setStatus(res.data.status);
      const logsRes = await ecuApi.getLogs();
      setLogs(logsRes.data);
    } catch (err) {}
  };

  useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, 2000);
    return () => clearInterval(interval);
  }, []);

  const handleConnect = async (port: string, baudrate: number) => {
    try {
      await ecuApi.connect(port, baudrate);
      toast.success(`Connected to ${port}`);
      fetchStatus();
    } catch (err) {
      toast.error(getErrorMessage(err, 'Connection failed'));
    }
  };

  const handleDisconnect = async () => {
    try {
      await ecuApi.disconnect();
      toast.success("Disconnected successfully");
      fetchStatus();
    } catch (err) {
      toast.error(getErrorMessage(err, 'Disconnection failed'));
    }
  };

  return (
    <div className={cx('dashboard-grid')}>
      <ConsoleLog logs={logs} />
      <ConnectionStatus 
        status={status} 
        onConnect={handleConnect} 
        onDisconnect={handleDisconnect} 
      />
    </div>
  );
};
