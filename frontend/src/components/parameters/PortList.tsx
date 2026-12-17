import React, { useState } from 'react';
import { Usb, Search, RefreshCw, Plug, ChevronDown, X } from 'lucide-react';
import { EcuStatusData } from '../../types';
import { CustomSelect } from '../common/CustomSelect';
import { ConfirmDialog } from '../common/ConfirmDialog';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/ParametersPage.module.scss';

const cx = classNames.bind(styles);

const BAUD_RATES: number[] = [9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600];
const DEFAULT_BAUD_RATE = 115200;
const MANUAL_ENTRY_KEY = '__manual__';

const baudRateOptions = BAUD_RATES.map(rate => ({ label: `${rate} bps`, value: String(rate) }));

interface Props {
  ports: string[];
  busyPorts: string[];
  savedPorts: string[];
  status: EcuStatusData | null;
  isScanning: boolean;
  baudrateByPort: Record<string, number>;
  lastUsedByPort: Record<string, number>;
  onScan: () => Promise<void>;
  onSetPortBaudrate: (port: string, baudrate: number) => void;
  onConnect: (port: string, baudrate: number) => Promise<void>;
  onDisconnect: () => Promise<void>;
  onForgetPort: (port: string) => void;
}

export const PortList: React.FC<Props> = ({
  ports,
  busyPorts,
  savedPorts,
  status,
  isScanning,
  baudrateByPort,
  lastUsedByPort,
  onScan,
  onSetPortBaudrate,
  onConnect,
  onDisconnect,
  onForgetPort,
}) => {
  const [keyword, setKeyword] = useState('');
  const [manualPort, setManualPort] = useState('');
  const [expandedPort, setExpandedPort] = useState<string | null>(null);
  const [pendingSwitch, setPendingSwitch] = useState<{ port: string; baudrate: number } | null>(null);

  const activePort = status?.connected ? status.port : null;
  // Most recently connected first; ports never connected from here keep their
  // natural order after them (detected, then remembered ones a scan cannot see —
  // Array.sort is stable). A port connected from outside this screen joins the
  // list too, so it always has a row to press Disconnect on.
  const knownPorts = [
    ...ports,
    ...savedPorts.filter(port => !ports.includes(port)),
  ];
  if (activePort && !knownPorts.includes(activePort)) knownPorts.push(activePort);
  knownPorts.sort((a, b) => (lastUsedByPort[b] ?? 0) - (lastUsedByPort[a] ?? 0));

  const visiblePorts = knownPorts.filter(port => port.toLowerCase().includes(keyword.trim().toLowerCase()));
  // The connected port is pinned to the head of the port rows, just under the manual row,
  // so it stays easy to find however long the list is.
  const pinnedPort = visiblePorts.find(port => port === activePort);
  const otherVisiblePorts = visiblePorts.filter(port => port !== activePort);

  const baudrateFor = (port: string): number => baudrateByPort[port] ?? DEFAULT_BAUD_RATE;

  /**
   * The rate travels with the request instead of being re-read from state:
   * the manual row writes baudrateByPort and connects in the same handler, and
   * that write is not visible until the next render.
   */
  const requestConnect = (port: string, baudrate: number) => {
    // Connecting elsewhere drops the ECU currently on the line — ask first.
    if (status?.connected && status.port !== port) {
      setPendingSwitch({ port, baudrate });
      return;
    }
    onConnect(port, baudrate);
  };

  const handleManualConnect = () => {
    const port = manualPort.trim();
    if (port === '') return;
    // The typed port carries the rate chosen on the manual row itself.
    const baudrate = baudrateFor(MANUAL_ENTRY_KEY);
    onSetPortBaudrate(port, baudrate);
    requestConnect(port, baudrate);
  };

  const handleConfirmSwitch = () => {
    const target = pendingSwitch;
    setPendingSwitch(null);
    if (target) onConnect(target.port, target.baudrate);
  };

  const renderPort = (port: string) => {
    const isActive = port === activePort;
    const isExpanded = expandedPort === port;
    const isDetected = ports.includes(port);
    const isBusyElsewhere = !isActive && busyPorts.includes(port);

    return (
      <div key={port} className={cx('port-entry', { active: isActive })}>
        <div className={cx('port-row')}>
          <span className={cx('port-row-icon')}><Usb size={18} /></span>
          <div className={cx('port-row-info')}>
            <div className={cx('port-row-name')}>{port}</div>
            <div className={cx('port-row-meta')}>
              {isActive
                ? `Connected @ ${status?.baudrate} bps`
                : isBusyElsewhere
                  ? 'In use by another operator'
                  : isDetected
                    ? `${baudrateFor(port)} bps`
                    : `Saved · ${baudrateFor(port)} bps · not detected`}
            </div>
          </div>
          {isActive ? (
            <button className={cx('btn', 'btn-secondary', 'btn-disconnect')} onClick={onDisconnect}>
              Disconnect
            </button>
          ) : (
            <button
              className={cx('btn', 'btn-secondary')}
              onClick={() => requestConnect(port, baudrateFor(port))}
              disabled={isBusyElsewhere}
            >
              {isBusyElsewhere ? 'In use elsewhere' : 'Connect'}
            </button>
          )}
          {savedPorts.includes(port) && !isActive && (
            <button
              className={cx('port-expand-btn', 'port-forget-btn')}
              onClick={() => onForgetPort(port)}
              aria-label={`Forget ${port}`}
              title="Forget this port"
            >
              <X size={16} />
            </button>
          )}
          <button
            className={cx('port-expand-btn')}
            onClick={() => setExpandedPort(isExpanded ? null : port)}
            aria-expanded={isExpanded}
            aria-label={`Settings for ${port}`}
          >
            <ChevronDown size={18} className={cx('port-chevron', { open: isExpanded })} />
          </button>
        </div>

        <div className={cx('port-detail', { collapsed: !isExpanded })}>
          <div className={cx('port-detail-inner')}>
            <label className={cx('port-detail-label')}>Baudrate</label>
            <div className={cx('port-baudrate-select')}>
              <CustomSelect
                value={String(baudrateFor(port))}
                onChange={v => onSetPortBaudrate(port, Number(v))}
                options={baudRateOptions}
                disabled={isActive}
              />
            </div>
            <p className={cx('port-detail-hint')}>
              Must match the rate this ECU runs at — the link stays silent otherwise.
            </p>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className={cx('card')}>
      <h2 className={cx('card-title')}><Usb size={20} /> Available Ports</h2>

      <div className={cx('ports-toolbar')}>
        <div className={cx('ports-search')}>
          <Search size={16} className={cx('ports-search-icon')} />
          <input
            type="text"
            className={cx('form-control', 'ports-search-input')}
            placeholder="Search available ports"
            value={keyword}
            onChange={e => setKeyword(e.target.value)}
          />
        </div>
        <button className={cx('btn', 'btn-secondary')} onClick={onScan} disabled={isScanning}>
          <RefreshCw size={16} className={cx({ 'icon-spinning': isScanning })} /> Refresh
        </button>
      </div>

      <div className={cx('port-list')}>
        {/* Ports the OS does not enumerate (virtual/remote adapters) still need a way in. */}
        <div className={cx('port-entry', 'port-entry-manual')}>
          <div className={cx('port-row')}>
            <span className={cx('port-row-title')}>Connect to a port manually</span>
            <input
              type="text"
              className={cx('form-control', 'port-manual-input')}
              placeholder="COM3"
              value={manualPort}
              onChange={e => setManualPort(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleManualConnect()}
            />
            <div className={cx('port-baudrate-select')}>
              <CustomSelect
                value={String(baudrateFor(MANUAL_ENTRY_KEY))}
                onChange={v => onSetPortBaudrate(MANUAL_ENTRY_KEY, Number(v))}
                options={baudRateOptions}
              />
            </div>
            <button
              className={cx('btn', 'btn-primary')}
              onClick={handleManualConnect}
              disabled={manualPort.trim() === ''}
            >
              <Plug size={16} /> Connect
            </button>
          </div>
        </div>

        {pinnedPort && renderPort(pinnedPort)}
        {otherVisiblePorts.map(renderPort)}

        {knownPorts.length === 0 && (
          <div className={cx('ports-empty')}>
            No serial port detected. Plug in an ECU, then press Refresh — or connect to one manually above.
          </div>
        )}
        {knownPorts.length > 0 && visiblePorts.length === 0 && (
          <div className={cx('ports-empty')}>No port matches "{keyword}".</div>
        )}
      </div>

      <ConfirmDialog
        open={pendingSwitch !== null}
        title="Switch port?"
        message={
          pendingSwitch
            ? `This will close the link on ${status?.port} and connect to ${pendingSwitch.port} @ ${pendingSwitch.baudrate} bps.`
            : ''
        }
        confirmLabel="Switch"
        onConfirm={handleConfirmSwitch}
        onCancel={() => setPendingSwitch(null)}
      />
    </div>
  );
};
