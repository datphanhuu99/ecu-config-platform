import React from 'react';
import { useLogStreamContext } from '../contexts/LogStreamContext';
import { ConsoleLog } from '../components/dashboard/ConsoleLog';

export const DashboardPage: React.FC = () => {
  const logs = useLogStreamContext();

  return <ConsoleLog logs={logs} />;
};
