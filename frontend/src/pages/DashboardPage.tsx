import React, { useState, useEffect } from 'react';
import { ecuApi } from '../api/ecuApi';
import { CommunicationLog } from '../types';
import { ConsoleLog } from '../components/dashboard/ConsoleLog';

export const DashboardPage: React.FC = () => {
  const [logs, setLogs] = useState<CommunicationLog[]>([]);

  const fetchLogs = async () => {
    try {
      const logsRes = await ecuApi.getLogs();
      setLogs(logsRes.data);
    } catch (err) {}
  };

  useEffect(() => {
    fetchLogs();
    const interval = setInterval(fetchLogs, 2000);
    return () => clearInterval(interval);
  }, []);

  return <ConsoleLog logs={logs} />;
};
