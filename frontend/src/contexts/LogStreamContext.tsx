import React, { createContext, useContext } from 'react';
import { LogStream, useLogStream } from '../hooks/useLogStream';

/**
 * One console feed for the whole app: Dashboard and Sending both render it, and
 * a single provider keeps one WebSocket open. It also means the history a
 * screen has built up survives switching tabs, instead of restarting from the
 * server's 200-entry snapshot on every mount.
 */
const LogStreamContext = createContext<LogStream | null>(null);

export const LogStreamProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const stream = useLogStream();

  return (
    <LogStreamContext.Provider value={stream}>
      {children}
    </LogStreamContext.Provider>
  );
};

export const useLogStreamContext = (): LogStream => {
  const stream = useContext(LogStreamContext);

  if (!stream) {
    throw new Error('useLogStreamContext must be used inside a LogStreamProvider');
  }

  return stream;
};
