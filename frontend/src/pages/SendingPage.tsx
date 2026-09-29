import React, { useState, useEffect } from 'react';
import { toast } from 'react-toastify';
import { commandApi } from '../api/commandApi';
import { ecuApi } from '../api/ecuApi';
import { useCommands } from '../hooks/useCommands';
import { useEcuConnectionContext } from '../contexts/EcuConnectionContext';
import { useLogStreamContext } from '../contexts/LogStreamContext';
import { TxCommand, TxCommandWithPayloads } from '../types';
import { Send, MousePointerClick, Zap, Search, Info, Terminal } from 'lucide-react';
import { CustomSelect } from '../components/common/CustomSelect';
import { LogTerminal } from '../components/common/LogTerminal';
import { Tooltip } from '../components/common/Tooltip';
import { maxValueForSize, toHexString } from '../utils/hexUtils';
import { buildTxFrame } from '../utils/frameBuilder';
import { getErrorMessage } from '../utils/errorUtils';
import classNames from 'classnames/bind';
import styles from '../assets/styles/SendingPage.module.scss';

const cx = classNames.bind(styles);

export const SendingPage: React.FC = () => {
  const { commands, fetchCommands } = useCommands();
  const { status } = useEcuConnectionContext();
  const logs = useLogStreamContext();
  const [selectedCmd, setSelectedCmd] = useState<TxCommandWithPayloads | null>(null);
  const [overrides, setOverrides] = useState<Record<string, string>>({});
  const [selectedOptionNames, setSelectedOptionNames] = useState<Record<string, string>>({});
  const [searchQuery, setSearchQuery] = useState('');
  const [isSending, setIsSending] = useState(false);

  useEffect(() => {
    fetchCommands();
  }, [fetchCommands]);

  const handleSelect = async (cmd: TxCommand) => {
    try {
      const res = await commandApi.getCommand(cmd.id);
      const full = res.data;
      setSelectedCmd(full);
      const initialOverrides: Record<string, string> = {};
      const initialOptionNames: Record<string, string> = {};
      full.payloads.forEach(p => {
        if (!p.id) return;
        if (p.type === 'INPUT') {
          initialOverrides[p.id] = p.value || '';
        } else {
          initialOverrides[p.id] = p.options[0]?.value || '';
          initialOptionNames[p.id] = p.options[0]?.name || '';
        }
      });
      setOverrides(initialOverrides);
      setSelectedOptionNames(initialOptionNames);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Failed to load command details.'));
    }
  };

  const handleOverrideChange = (payloadId: string, val: string) => {
    setOverrides(prev => ({ ...prev, [payloadId]: val }));
  };

  const sortedPayloads = selectedCmd ? [...selectedCmd.payloads].sort((a, b) => a.sequence - b.sequence) : [];

  const handleSend = async () => {
    if (!selectedCmd) return;

    // Catch bad values before they reach the wire — the same rules the backend enforces.
    const result = buildTxFrame(selectedCmd, overrides);
    if (!result.ok) {
      toast.error(result.error);
      return;
    }

    // The API keys the payload by field name, while the form keys it by field id.
    const payload: Record<string, string> = {};
    sortedPayloads.forEach(p => {
      if (p.id) payload[p.name] = overrides[p.id] ?? '';
    });

    setIsSending(true);
    try {
      const res = await ecuApi.sendCustomCommand(selectedCmd.id, payload);
      // Report the frame the backend actually wrote, COBS included.
      toast.success(`TX → ${res.data.frame_hex.match(/.{1,2}/g)?.join(' ')}`, { autoClose: 8000 });
    } catch (err) {
      toast.error(getErrorMessage(err, 'Failed to send command'));
    } finally {
      setIsSending(false);
    }
  };

  const filteredCommands = commands.filter(c => {
    const q = searchQuery.toLowerCase();
    return (
      c.name.toLowerCase().includes(q) ||
      (c.description && c.description.toLowerCase().includes(q)) ||
      c.opcode.toString().includes(q) ||
      toHexString(c.opcode, 2).toLowerCase().includes(q.replace(/^0x/, ''))
    );
  });

  return (
    <div className={cx('sending-grid')}>
      {/* LEFT COLUMN: Command Selection */}
      <div className={cx('card', 'select-card')}>
        <h2 className={cx('card-title')}><MousePointerClick size={20} /> Select Command</h2>

        <div className={cx('search-wrap', 'search-wrap-full')}>
          <Search size={16} className={cx('search-icon')} />
          <input
            type="text"
            className={cx('form-control')}
            placeholder="Search commands..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>

        <div className={cx('commands-list-col')}>
          {filteredCommands.map(c => (
            <div
              key={c.id}
              className={cx('selectable-cmd', { selected: selectedCmd?.id === c.id })}
              onClick={() => handleSelect(c)}
            >
              <div className={cx('cmd-name')}>{c.name}</div>
              {c.description && <div className={cx('cmd-desc')}>{c.description}</div>}
              <div className={cx('cmd-meta')}>
                Opcode: <span className={cx('cmd-hex')}>0x{toHexString(c.opcode, 2)}</span>
              </div>
            </div>
          ))}
          {commands.length > 0 && filteredCommands.length === 0 && (
            <div className={cx('list-empty')}>No matching commands.</div>
          )}
          {commands.length === 0 && <div className={cx('list-empty')}>No commands configured.</div>}
        </div>
      </div>

      {/* RIGHT COLUMN: Execute Command & Send to ECU */}
      <div className={cx('card', 'execute-card')}>
        <h2 className={cx('card-title')}><Zap size={20} /> Execute Command</h2>

        {!selectedCmd ? (
          <div className={cx('empty-selection')}>
            <MousePointerClick size={32} className={cx('empty-selection-icon')} />
            Select a command from the left panel
          </div>
        ) : (
          <div className={cx('execute-body')}>
            <div className={cx('cmd-summary')}>
              <h3 className={cx('cmd-summary-title')}>
                {selectedCmd.name}{' '}
                <span style={{ fontSize: '0.8em', opacity: 0.75, fontWeight: 'normal' }}>
                  (Opcode: 0x{toHexString(selectedCmd.opcode, 2)})
                </span>
              </h3>
              <div className={cx('cmd-summary-desc')}>
                {selectedCmd.description || 'No description provided for this command.'}
              </div>
            </div>

            {/* Payload fields */}
            <div className={cx('payload-fields-list')}>
              {sortedPayloads.map(p => (
                <div key={p.id} className={cx('override-row')}>
                  <label className={cx('override-key')}>
                    <span className={cx('override-key-inner')}>
                      {p.name}
                      {p.description && (
                        <Tooltip content={p.description}>
                          <Info size={14} />
                        </Tooltip>
                      )}
                    </span>
                  </label>
                  <div className={cx('override-val')}>
                    {p.type === 'SELECT' ? (
                      <CustomSelect
                        value={p.id ? (selectedOptionNames[p.id] ?? p.options[0]?.name ?? '') : ''}
                        onChange={optName => {
                          const pid = p.id;
                          if (!pid) return;
                          setSelectedOptionNames(prev => ({ ...prev, [pid]: optName }));
                          const opt = p.options.find(o => o.name === optName);
                          if (opt) handleOverrideChange(pid, opt.value);
                        }}
                        options={p.options.map(o => ({ label: o.name, value: o.name }))}
                      />
                    ) : (
                      <input
                        type="text"
                        className={cx('form-control')}
                        value={p.id ? overrides[p.id] ?? '' : ''}
                        placeholder={`Decimal (0-${maxValueForSize(p.size)})`}
                        onChange={e => p.id && handleOverrideChange(p.id, e.target.value.replace(/[^0-9]/g, ''))}
                      />
                    )}
                  </div>
                </div>
              ))}
              {sortedPayloads.length === 0 && (
                <div className={cx('list-empty', 'italic')}>This command has no payload fields.</div>
              )}
            </div>

            {!status?.connected && (
              <div className={cx('send-note')}>
                No open port — connect to one on the Parameters screen first.
              </div>
            )}

            <button
              className={cx('btn', 'btn-primary', 'btn-send')}
              onClick={handleSend}
              disabled={isSending || !status?.connected}
              title={status?.connected ? 'Send this command to the ECU' : 'Connect to a port first'}
            >
              <Send size={18} /> {isSending ? 'Sending…' : 'Send to ECU'}
            </button>
          </div>
        )}
      </div>

      {/* RIGHT COLUMN: the same feed the Dashboard shows, parked beside the form
          so a sent frame and the ECU's reply are visible without leaving here. */}
      <div className={cx('card', 'log-card')}>
        <h2 className={cx('card-title')}><Terminal size={20} /> Console log</h2>
        <LogTerminal logs={logs} className={cx('log-card-terminal')} />
      </div>
    </div>
  );
};
