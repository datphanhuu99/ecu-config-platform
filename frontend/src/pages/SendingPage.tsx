import React, { useState, useEffect } from 'react';
import { toast } from 'react-toastify';
import { commandApi } from '../api/commandApi';
import { ecuApi } from '../api/ecuApi';
import { CustomCommand } from '../types';
import { Send, MousePointerClick, Zap, Search, Info } from 'lucide-react';
import { calculateCrc16, toHexString } from '../utils/hexUtils';
import axios from 'axios';
import classNames from 'classnames/bind';
import styles from '../assets/styles/SendingPage.module.scss';

const cx = classNames.bind(styles);

export const SendingPage: React.FC = () => {
  const [commands, setCommands] = useState<CustomCommand[]>([]);
  const [selectedCmd, setSelectedCmd] = useState<CustomCommand | null>(null);
  const [overrides, setOverrides] = useState<Record<string, string>>({});
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    fetchCommands();
  }, []);

  const fetchCommands = async () => {
    try {
      const res = await commandApi.getCommands();
      setCommands(res.data);
    } catch (err) {
      console.error("Failed to load commands", err);
    }
  };

  const handleSelect = (cmd: CustomCommand) => {
    setSelectedCmd(cmd);
    // Initialize overrides with default values
    const initialOverrides: Record<string, string> = {};
    Object.entries(cmd.payload || {}).forEach(([k, v]: any) => {
      initialOverrides[k] = v.value || '';
    });
    setOverrides(initialOverrides);
  };

  const handleOverrideChange = (key: string, val: string) => {
    setOverrides(prev => ({ ...prev, [key]: val }));
  };

  const handleSend = async () => {
    if (!selectedCmd) return;
    
    const hexStr = Object.values(overrides).map(v => v.replace(/\s+/g, '')).join('');
    if (!/^[0-9A-Fa-f]*$/.test(hexStr)) {
        toast.warning("Invalid Payload Data! Please enter only Hex characters.");
        return;
    }

    try {
      await ecuApi.sendCustomCommand(selectedCmd.id, overrides);
      toast.success("Command sent successfully!");
    } catch (err: unknown) {
      let errorMsg = "Unknown error";
      if (axios.isAxiosError(err)) {
        errorMsg = err.response?.data?.detail || err.message;
      } else if (err instanceof Error) {
        errorMsg = err.message;
      }
      toast.error(`Failed to send command: ${errorMsg}`);
    }
  };

  // Compute live frame
  let cmdHex = '00';
  let lenHex = '0000';
  let dataHex = '';
  let crcHex = '0000';
  let isValidData = true;

  let hexStr = '';

  if (selectedCmd) {
    cmdHex = toHexString(selectedCmd.cmd, 2);
    hexStr = Object.values(overrides).map(v => v.replace(/\s+/g, '')).join('');
    isValidData = /^[0-9A-Fa-f]*$/.test(hexStr);

    if (isValidData && hexStr !== '') {
      dataHex = hexStr.length % 2 !== 0 ? '0' + hexStr : hexStr;
      dataHex = dataHex.toUpperCase();
    }

    if (isValidData) {
      const dataLenBytes = dataHex.length / 2;
      lenHex = toHexString(dataLenBytes, 4);
      const crcInput = cmdHex + lenHex + dataHex;
      const crc = calculateCrc16(crcInput);
      crcHex = toHexString(crc, 4);
    }
  }

  const filteredCommands = commands.filter(c => {
    const q = searchQuery.toLowerCase();
    return c.name.toLowerCase().includes(q) || (c.description && c.description.toLowerCase().includes(q));
  });

  return (
    <div className={cx('sending-grid')}>
      {/* LEFT COLUMN: Command Selection */}
      <div className={cx('card')}>
        <h2 className={cx('card-title')}><MousePointerClick size={20} /> Select Command</h2>
        
        <div style={{ position: 'relative', marginBottom: '1rem' }}>
          <Search size={16} style={{ position: 'absolute', left: '10px', top: '10px', color: '#64748b' }} />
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
                CMD: <span className={cx('cmd-hex')}>0x{c.cmd.toString(16).toUpperCase().padStart(2,'0')}</span>
              </div>
            </div>
          ))}
          {commands.length > 0 && filteredCommands.length === 0 && (
            <div style={{color: '#64748b', textAlign: 'center', padding: '1rem 0'}}>No matching commands.</div>
          )}
          {commands.length === 0 && <div style={{color: '#64748b', textAlign: 'center'}}>No commands configured.</div>}
        </div>
      </div>

      {/* RIGHT COLUMN: Execution & Overrides */}
      <div className={cx('card')}>
        <h2 className={cx('card-title')}><Zap size={20} /> Execute Command</h2>
        
        {!selectedCmd ? (
          <div className={cx('empty-selection')}>
            <MousePointerClick size={32} style={{ marginBottom: '1rem', opacity: 0.5 }} />
            Select a command from the left panel to execute
          </div>
        ) : (
          <div>
            <div style={{ marginBottom: '1.5rem' }}>
              <h3 style={{ fontSize: '1.1rem', color: '#f8fafc', marginBottom: '0.25rem' }}>{selectedCmd.name}</h3>
              <div style={{ color: '#94a3b8', fontSize: '0.9rem' }}>
                {selectedCmd.description || 'No description provided for this command.'}
              </div>
            </div>

            {/* Overrides Form */}
            <div style={{ marginBottom: '2rem' }}>
              {Object.entries(overrides).map(([key, val]) => (
                <div key={key} className={cx('override-row')}>
                  <div className={cx('override-key')}>
                    <span style={{ display: 'inline-flex', alignItems: 'center' }}>
                      {key}
                      {selectedCmd.payload && selectedCmd.payload[key] && selectedCmd.payload[key].note && (
                        <span title={selectedCmd.payload[key].note} style={{ display: 'inline-flex', marginLeft: '6px', cursor: 'help' }}>
                          <Info 
                            size={14} 
                            color="#38bdf8" 
                          />
                        </span>
                      )}
                    </span>
                  </div>
                  <div className={cx('override-val')}>
                    <input 
                      type="text" 
                      className={cx('form-control')} 
                      value={val} 
                      placeholder="Hex"
                      onChange={e => handleOverrideChange(key, e.target.value.replace(/[^0-9A-Fa-f]/gi, '').toUpperCase())}
                    />
                  </div>
                </div>
              ))}
              {Object.keys(overrides).length === 0 && (
                <div style={{ color: '#64748b', fontStyle: 'italic', padding: '1rem 0' }}>This command has no payload data.</div>
              )}
            </div>

            {/* Live Preview */}
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: '#38bdf8', marginBottom: '0.5rem' }}>Final UART Frame</label>
            <div style={{ background: '#020617', padding: '1rem', borderRadius: '8px', border: '1px solid rgba(56, 189, 248, 0.2)', fontFamily: 'monospace', marginBottom: '1.5rem' }}>
              <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                <span style={{ padding: '0.2rem 0.5rem', background: 'rgba(255,255,255,0.1)', borderRadius: '4px' }}>
                  <span style={{ color: '#94a3b8' }}>CMD:</span> <span style={{ color: '#f8fafc' }}>0x{cmdHex}</span>
                </span>
                <span style={{ padding: '0.2rem 0.5rem', background: 'rgba(255,255,255,0.1)', borderRadius: '4px' }}>
                  <span style={{ color: '#94a3b8' }}>LEN:</span> <span style={{ color: '#f8fafc' }}>0x{lenHex}</span>
                </span>
                <span style={{ padding: '0.2rem 0.5rem', background: 'rgba(255,255,255,0.1)', borderRadius: '4px' }}>
                  <span style={{ color: '#94a3b8' }}>DATA:</span> <span style={{ color: '#10b981' }}>{dataHex ? `0x${dataHex}` : 'Empty'}</span>
                </span>
                <span style={{ padding: '0.2rem 0.5rem', background: 'rgba(255,255,255,0.1)', borderRadius: '4px' }}>
                  <span style={{ color: '#94a3b8' }}>CRC:</span> <span style={{ color: '#ef4444' }}>0x{crcHex}</span>
                </span>
              </div>
              {!isValidData && hexStr.length > 0 && (
                <div style={{ color: '#ef4444', fontSize: '0.8rem', marginTop: '0.5rem' }}>⚠️ Invalid Payload Data (Must be Hex: 0-9, A-F)</div>
              )}
            </div>

            <button className={cx('btn', 'btn-primary', 'btn-send')} onClick={handleSend} disabled={!isValidData}>
              <Send size={18} /> Send to ECU
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
