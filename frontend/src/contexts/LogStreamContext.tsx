import React, { createContext, useContext } from 'react';
import { useLogStream } from '../hooks/useLogStream';
import { EcuLogEntry } from '../types';

/**
 * One console feed for the whole app: Dashboard and Sending both render it, and
 * a single provider keeps one WebSocket open. It also means the history a
 * screen has built up survives switching tabs, instead of restarting from the
 * server's 200-entry snapshot on every mount.
 */
const LogStreamContext = createContext<EcuLogEntry[] | null>(null);

export const LogStreamProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const logs = useLogStream();

  return (
    <LogStreamContext.Provider value={logs}>
      {children}
    </LogStreamContext.Provider>
  );
};

export const useLogStreamContext = (): EcuLogEntry[] => {
  const logs = useContext(LogStreamContext);

  if (!logs) {
    throw new Error('useLogStreamContext must be used inside a LogStreamProvider');
  }

  return logs;
};
