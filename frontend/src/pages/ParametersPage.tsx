import React from 'react';
import { useEcuConnectionContext } from '../contexts/EcuConnectionContext';
import { ConnectionStatus } from '../components/parameters/ConnectionStatus';
import { PortList } from '../components/parameters/PortList';
import classNames from 'classnames/bind';
import styles from '../assets/styles/ParametersPage.module.scss';

const cx = classNames.bind(styles);

export const ParametersPage: React.FC = () => {
  const {
    status, ports, busyPorts, savedPorts, isScanning, scanPorts, connect, disconnect,
    baudrateByPort, lastUsedByPort, setPortBaudrate, forgetPort,
  } = useEcuConnectionContext();

  return (
    <div className={cx('parameters-page')}>
      <ConnectionStatus status={status} />
      <PortList
        ports={ports}
        busyPorts={busyPorts}
        savedPorts={savedPorts}
        status={status}
        isScanning={isScanning}
        baudrateByPort={baudrateByPort}
        lastUsedByPort={lastUsedByPort}
        onScan={scanPorts}
        onSetPortBaudrate={setPortBaudrate}
        onConnect={connect}
        onDisconnect={disconnect}
        onForgetPort={forgetPort}
      />
    </div>
  );
};
