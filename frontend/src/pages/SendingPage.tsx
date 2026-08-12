import React, { useState, useEffect } from 'react';
import { toast } from 'react-toastify';
import { commandApi } from '../api/commandApi';
import { useCommands } from '../hooks/useCommands';
import { TxCommand, TxCommandWithPayloads } from '../types';
import { Send, MousePointerClick, Zap, Search, Info } from 'lucide-react';
import { CustomSelect } from '../components/common/CustomSelect';
import { Tooltip } from '../components/common/Tooltip';
import { maxValueForSize, toHexString } from '../utils/hexUtils';
import { buildTxFrame } from '../utils/frameBuilder';
import { getErrorMessage } from '../utils/errorUtils';
import classNames from 'classnames/bind';
import styles from '../assets/styles/SendingPage.module.scss';

const cx = classNames.bind(styles);

export const SendingPage: React.FC = () => {
  const { commands, fetchCommands } = useCommands();
  const [selectedCmd, setSelectedCmd] = useState<TxCommandWithPayloads | null>(null);
  const [overrides, setOverrides] = useState<Record<number, string>>({});
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    fetchCommands();
  }, [fetchCommands]);

  const handleSelect = async (cmd: TxCommand) => {
    try {
      const res = await commandApi.getCommand(cmd.id);
      const full = res.data;
      setSelectedCmd(full);
      const initialOverrides: Record<number, string> = {};
      full.payloads.forEach(p => {
        if (!p.id) return;
        initialOverrides[p.id] = p.type === 'INPUT'
          ? (p.value || '')
          : (p.options[0]?.value || '');
      });
      setOverrides(initialOverrides);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Failed to load command details.'));
    }
  };

  const handleOverrideChange = (payloadId: number, val: string) => {
    setOverrides(prev => ({ ...prev, [payloadId]: val }));
  };

  const sortedPayloads = selectedCmd ? [...selectedCmd.payloads].sort((a, b) => a.sequence - b.sequence) : [];

  const handleSendPreview = () => {
    if (!selectedCmd) return;

    const result = buildTxFrame(selectedCmd, overrides);
    if (!result.ok) {
      toast.error(result.error);
      return;
    }

    toast.info(`TX → ${result.frame.match(/.{1,2}/g)?.join(' ')}`, { autoClose: 8000 });
  };

  const filteredCommands = commands.filter(c => {
    const q = searchQuery.toLowerCase();
    return c.name.toLowerCase().includes(q) || (c.description && c.description.toLowerCase().includes(q));
  });

  return (
    <div className={cx('sending-grid')}>
      {/* LEFT COLUMN: Command Selection */}
      <div className={cx('card', 'select-card')}>
        <h2 className={cx('card-title')}><MousePointerClick size={20} /> Select Command</h2>

        <div style={{ position: 'relative', marginBottom: '1rem' }}>
          <Search size={16} style={{ position: 'absolute', left: '10px', top: '10px', color: 'var(--muted)' }} />
          <input
            type="text"
            className={cx('form-control')}
            placeholder="Search commands..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{ paddingLeft: '36px' }}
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
                ID: <span className={cx('cmd-hex')}>0x{toHexString(c.id, 2)}</span>
              </div>
            </div>
          ))}
          {commands.length > 0 && filteredCommands.length === 0 && (
            <div style={{ color: 'var(--muted)', textAlign: 'center', padding: '1rem 0' }}>No matching commands.</div>
          )}
          {commands.length === 0 && <div style={{ color: 'var(--muted)', textAlign: 'center' }}>No commands configured.</div>}
        </div>
      </div>

      {/* RIGHT COLUMN: Payload preview (read-only — no send backend yet) */}
      <div className={cx('card', 'execute-card')}>
        <h2 className={cx('card-title')}><Zap size={20} /> Execute Command</h2>

        {!selectedCmd ? (
          <div className={cx('empty-selection')}>
            <MousePointerClick size={32} style={{ marginBottom: '1rem', opacity: 0.5 }} />
            Select a command from the left panel
          </div>
        ) : (
          <div className={cx('execute-body')}>
            <div style={{ marginBottom: '1.5rem' }}>
              <h3 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--ink)', marginBottom: '0.25rem' }}>{selectedCmd.name}</h3>
              <div style={{ color: 'var(--body)', fontSize: '0.9rem' }}>
                {selectedCmd.description || 'No description provided for this command.'}
              </div>
            </div>

            {/* Payload fields */}
            <div className={cx('payload-fields-list')}>
              {sortedPayloads.map(p => (
                <div key={p.id} className={cx('override-row')}>
                  <label className={cx('override-key')}>
                    <span style={{ display: 'inline-flex', alignItems: 'center' }}>
                      {p.name}
                      {p.description && (
                        <Tooltip content={p.description}>
                          <Info size={14} style={{ marginLeft: '6px' }} />
                        </Tooltip>
                      )}
                    </span>
                  </label>
                  <div className={cx('override-val')}>
                    {p.type === 'SELECT' ? (
                      <CustomSelect
                        value={p.id ? overrides[p.id] ?? '' : ''}
                        onChange={v => p.id && handleOverrideChange(p.id, v)}
                        options={p.options.map(o => ({ label: o.name, value: o.value }))}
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
                <div style={{ color: 'var(--muted)', fontStyle: 'italic', padding: '1rem 0' }}>This command has no payload fields.</div>
              )}
            </div>

            <div style={{ color: 'var(--muted)', fontSize: '0.85rem' }}>
              Backend UART layer isn't implemented yet — this previews the frame that would be sent.
            </div>

            <button className={cx('btn', 'btn-primary', 'btn-send')} onClick={handleSendPreview} title="Preview the frame that would be sent to the ECU">
              <Send size={18} /> Send to ECU
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
