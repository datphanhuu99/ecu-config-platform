import React, { useState, useEffect, useCallback } from 'react';
import { ecuApi } from '../api/ecuApi';
import { CommunicationLog } from '../types';
import { ConsoleLog } from '../components/dashboard/ConsoleLog';

/** Poll fast while the backend answers, back off once it stops. */
const POLL_HEALTHY_MS = 2000;
const POLL_UNREACHABLE_MS = 15000;

export const DashboardPage: React.FC = () => {
  const [logs, setLogs] = useState<CommunicationLog[]>([]);

  const refreshLogs = useCallback(async (): Promise<boolean> => {
    try {
      const res = await ecuApi.getLogs();
      setLogs(res.data);
      return true;
    } catch {
      // Backend unreachable — keep the frames already on screen rather than
      // blanking the console, but slow the polling down until it answers again.
      return false;
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    let timer: number | undefined;

    const tick = async () => {
      const reachable = await refreshLogs();
      if (cancelled) return;
      timer = window.setTimeout(tick, reachable ? POLL_HEALTHY_MS : POLL_UNREACHABLE_MS);
    };

    tick();
    return () => {
      cancelled = true;
      if (timer !== undefined) window.clearTimeout(timer);
    };
  }, [refreshLogs]);

  return <ConsoleLog logs={logs} />;
};
