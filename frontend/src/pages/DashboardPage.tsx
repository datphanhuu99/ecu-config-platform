import React, { useState, useEffect, useCallback } from 'react';
import { toast } from 'react-toastify';
import { ecuApi } from '../api/ecuApi';
import { EcuStatusData, CommunicationLog } from '../types';
import { ConsoleLog } from '../components/dashboard/ConsoleLog';
import { ConnectionStatus } from '../components/dashboard/ConnectionStatus';
import { getErrorMessage } from '../utils/errorUtils';
import classNames from 'classnames/bind';
import styles from '../assets/styles/DashboardPage.module.scss';

const cx = classNames.bind(styles);

/** Poll fast while the backend answers, back off once it stops. */
const POLL_HEALTHY_MS = 2000;
const POLL_UNREACHABLE_MS = 15000;

export const DashboardPage: React.FC = () => {
  const [status, setStatus] = useState<EcuStatusData | null>(null);

  // GET /api/v1/ecu/logs does not exist on the backend (it only exposes /ports,
  // /status, /connect, /disconnect and /{command_id}/send), so polling it just
  // produced a failed request on every tick. The console stays empty until that
  // endpoint — and the CommunicationLog storage behind it — actually ships.
  const logs: CommunicationLog[] = [];

  const refreshStatus = useCallback(async (): Promise<boolean> => {
    try {
      const res = await ecuApi.getStatus();
      setStatus(res.data.status);
      return true;
    } catch {
      // Losing the backend must not leave a stale "CONNECTED" pill on screen —
      // we cannot know the UART state once the server is unreachable.
      setStatus(null);
      return false;
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    let timer: number | undefined;

    const tick = async () => {
      const reachable = await refreshStatus();
      if (cancelled) return;
      timer = window.setTimeout(tick, reachable ? POLL_HEALTHY_MS : POLL_UNREACHABLE_MS);
    };

    tick();
    return () => {
      cancelled = true;
      if (timer !== undefined) window.clearTimeout(timer);
    };
  }, [refreshStatus]);

  const handleConnect = async (port: string, baudrate: number) => {
    try {
      await ecuApi.connect(port, baudrate);
      toast.success(`Connected to ${port}`);
      refreshStatus();
    } catch (err) {
      toast.error(getErrorMessage(err, 'Connection failed'));
    }
  };

  const handleDisconnect = async () => {
    try {
      await ecuApi.disconnect();
      toast.success("Disconnected successfully");
      refreshStatus();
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
