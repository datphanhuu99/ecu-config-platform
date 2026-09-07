import React, { createContext, useContext } from 'react';
import { useEcuConnection, EcuConnection } from '../hooks/useEcuConnection';

/**
 * One UART link state for the whole app: the header shows it on every page,
 * the Parameters screen drives it. A single provider keeps one status poller
 * instead of one per screen.
 */
const EcuConnectionContext = createContext<EcuConnection | null>(null);

export const EcuConnectionProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const connection = useEcuConnection();

  return (
    <EcuConnectionContext.Provider value={connection}>
      {children}
    </EcuConnectionContext.Provider>
  );
};

export const useEcuConnectionContext = (): EcuConnection => {
  const connection = useContext(EcuConnectionContext);

  if (!connection) {
    throw new Error('useEcuConnectionContext must be used inside an EcuConnectionProvider');
  }

  return connection;
};
