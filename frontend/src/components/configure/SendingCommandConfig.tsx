import React, { useState, useEffect } from 'react';
import { toast } from 'react-toastify';
import { commandApi } from '../../api/commandApi';
import { useCommands } from '../../hooks/useCommands';
import { Save, Plus, Trash2, Code, Eye, Edit2, Search } from 'lucide-react';
import { calculateCrc16, toHexString } from '../../utils/hexUtils';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/CmdConfigPage.module.scss';

const cx = classNames.bind(styles);

export const SendingCommandConfig: React.FC = () => {
  const { commands, fetchCommands } = useCommands();
  const [editingCommandId, setEditingCommandId] = useState<number | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [name, setName] = useState('');
  const [cmd, setCmd] = useState('');
  const [description, setDescription] = useState('');
  const [fields, setFields] = useState<{key: string; value: string; note: string}[]>([]);

  const cleanCmd = cmd.replace(/\s+/g, '');
  const isValidCmd = cleanCmd === '' || (/^[0-9A-Fa-f]{1,2}$/.test(cleanCmd));

  const hexStr = fields.map(f => f.value.replace(/\s+/g, '')).join('');
  const isValidData = hexStr === '' || /^[0-9A-Fa-f]*$/.test(hexStr);

  let dataHex = '';
  if (isValidData && hexStr !== '') {
    dataHex = hexStr.length % 2 !== 0 ? '0' + hexStr : hexStr;
    dataHex = dataHex.toUpperCase();
  }

  useEffect(() => {
    fetchCommands();
  }, [fetchCommands]);

  const handleSave = async () => {
    if (!name.trim()) { toast.warning("Please enter a Command Name."); return; }
    if (!cleanCmd || !isValidCmd) { toast.warning("Invalid CMD Hex (must be 1-2 Hex characters)."); return; }
    if (!isValidData) { toast.warning("Invalid Payload Data (only Hex characters allowed)."); return; }

    try {
      const payload: Record<string, any> = {};
      fields.forEach(f => {
        if(f.key) payload[f.key] = { value: f.value, note: f.note };
      });
      if (editingCommandId) {
        await commandApi.updateCommand(editingCommandId, { name, cmd: parseInt(cleanCmd, 16), payload, description });
        toast.success("Command updated successfully!");
        setEditingCommandId(null);
      } else {
        await commandApi.createCommand({ name, cmd: parseInt(cleanCmd, 16), payload, description });
        toast.success("Command saved successfully!");
      }
      fetchCommands();
      setFields([]);
      setName('');
      setDescription('');
      setCmd('');
    } catch (err) {
      toast.error(editingCommandId ? "Error updating command." : "Error saving command.");
    }
  };

  const handleEditCommand = (c: any) => {
    setEditingCommandId(c.id);
    setName(c.name);
    setCmd(c.cmd.toString(16).toUpperCase().padStart(2, '0'));
    setDescription(c.description || '');
    const loadedFields = Object.entries(c.payload || {}).map(([k, v]: any) => ({
      key: k,
      value: v.value || '',
      note: v.note || ''
    }));
    setFields(loadedFields);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleCancelEdit = () => {
    setEditingCommandId(null);
    setName('');
    setCmd('');
    setDescription('');
    setFields([]);
  };

  const handleFieldKeyChange = (index: number, val: string) => {
    const nf = [...fields];
    nf[index].key = val;
    setFields(nf);
  };

  const handleFieldValueChange = (index: number, val: string) => {
    const nf = [...fields];
    nf[index].value = val.replace(/[^0-9A-Fa-f]/gi, '').toUpperCase();
    setFields(nf);
  };

  const handleFieldNoteChange = (index: number, val: string) => {
    const nf = [...fields];
    nf[index].note = val;
    setFields(nf);
  };

  const handleAddField = () => {
    setFields([...fields, {key: '', value: '', note: ''}]);
  };

  const handleRemoveField = (index: number) => {
    const nf = [...fields];
    nf.splice(index, 1);
    setFields(nf);
  };

  const handleDeleteCommand = async (id: number) => {
    try {
      await commandApi.deleteCommand(id);
      toast.success("Command deleted successfully!");
      fetchCommands();
    } catch (err) {
      toast.error("Error deleting command.");
    }
  };

  // --- Live Frame Preview Calculation ---
  const rawCmd = parseInt(cleanCmd || '0', 16);
  const cmdHex = toHexString(rawCmd, 2);

  let lenHex = '0000';
  let crcHex = '0000';

  if (isValidData && isValidCmd) {
    const dataLenBytes = dataHex.length / 2;
    lenHex = toHexString(dataLenBytes, 4);
    const crcInput = cmdHex + lenHex + dataHex;
    const crc = calculateCrc16(crcInput);
    crcHex = toHexString(crc, 4);
  }

  const filteredCommands = commands.filter(c => 
    c.name.toLowerCase().includes(searchQuery.toLowerCase()) || 
    c.cmd.toString(16).toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <>
      {/* --- LIVE PREVIEW (TOP FULL WIDTH) --- */}
      <div className={cx('card')} style={{ marginBottom: '1.5rem' }}>
        <h2 className={cx('card-title')}><Eye size={20} /> Live Frame Preview</h2>
        <div>
          <div className={cx('live-preview-box')}>
            <div className={cx('preview-badges')}>
              <span className={cx('preview-badge')}>
                <span className={cx('badge-lbl')}>CMD:</span> <span className={cx('badge-val')}>0x{cmdHex}</span>
              </span>
              <span className={cx('preview-badge')}>
                <span className={cx('badge-lbl')}>LEN:</span> <span className={cx('badge-val')}>0x{lenHex}</span>
              </span>
              <span className={cx('preview-badge')}>
                <span className={cx('badge-lbl')}>DATA:</span> <span className={cx('badge-val', 'green')}>{dataHex ? `0x${dataHex}` : 'Empty'}</span>
              </span>
              <span className={cx('preview-badge')}>
                <span className={cx('badge-lbl')}>CRC:</span> <span className={cx('badge-val', 'red')}>0x{crcHex}</span>
              </span>
            </div>
            {!isValidCmd && cleanCmd.length > 0 && (
              <div className={cx('preview-error')}>⚠️ Invalid CMD Hex (1-2 characters 0-9, A-F)</div>
            )}
            {!isValidData && hexStr.length > 0 && (
              <div className={cx('preview-error')}>⚠️ Invalid Payload Data (Must be Hex: 0-9, A-F)</div>
            )}
          </div>
        </div>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          <div className={cx('card')}>
            <h2 className={cx('card-title')}><Code size={20} /> {editingCommandId ? 'Edit Custom Command' : 'New Custom Command'}</h2>
            <div className={cx('form-row')}>
              <div className={cx('form-group', 'form-col')}>
                  <label>Command Name</label>
                  <input type="text" className={cx('form-control')} placeholder="Set Motor Speed" value={name} onChange={e => setName(e.target.value)} />
              </div>
              <div className={cx('form-group', 'form-col')}>
                  <label>CMD Hex Code (0x)</label>
                  <input type="text" className={cx('form-control')} placeholder="1A" value={cmd} onChange={e => setCmd(e.target.value)} />
              </div>
            </div>
            
            <label className={cx('payload-label')}>Payload Data (Key-Value)</label>
            <div className={cx('payload-container')}>
                {fields.map((f, i) => (
                    <div key={i} className={cx('payload-row')}>
                      <input type="text" className={cx('form-control')} placeholder="Key (Speed)" value={f.key} onChange={e => handleFieldKeyChange(i, e.target.value)} />
                      <input type="text" className={cx('form-control')} placeholder="Value Hex (FF)" value={f.value} onChange={e => handleFieldValueChange(i, e.target.value)} />
                      <input type="text" className={cx('form-control')} placeholder="Note (Optional)" value={f.note} onChange={e => handleFieldNoteChange(i, e.target.value)} />
                      <button 
                        className={cx('btn', 'btn-secondary', 'btn-delete')} 
                        style={{ padding: '0 0.75rem', display: 'flex', alignItems: 'center' }} 
                        onClick={() => handleRemoveField(i)}
                        title="Remove field"
                      >
                        <Trash2 size={16} />
                      </button>
                    </div>
                ))}
                {fields.length === 0 && (
                  <div style={{ color: '#64748b', fontStyle: 'italic', padding: '0.5rem 0', textAlign: 'center' }}>
                    No payload fields added. Command will be sent without data.
                  </div>
                )}
                <button className={cx('btn', 'btn-dashed', 'btn-add-field')} onClick={handleAddField}>
                    <Plus size={16} /> Add Field
                </button>
            </div>

            <div className={cx('form-group')} style={{ marginBottom: '1.25rem' }}>
                <label>Description (Optional)</label>
                <textarea className={cx('form-control')} placeholder="Enter command description..." value={description} onChange={e => setDescription(e.target.value)} rows={3} style={{ resize: 'vertical', minHeight: '80px' }} />
            </div>

            <div style={{ display: 'flex', gap: '1rem' }}>
              <button className={cx('btn', 'btn-primary')} onClick={handleSave} style={{ flex: 1 }}>
                  <Save size={18} /> {editingCommandId ? "Update Command" : "Save Command"}
              </button>
              {editingCommandId && (
                <button className={cx('btn', 'btn-secondary')} onClick={handleCancelEdit} style={{ flex: 1 }}>
                    Cancel Edit
                </button>
              )}
            </div>
          </div>

        <div className={cx('card')}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem' }}>
            <h2 className={cx('card-title')} style={{ marginBottom: 0 }}><Save size={20} /> Saved Commands</h2>
            <div style={{ position: 'relative', width: '250px' }}>
               <Search size={16} style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: '#64748b' }} />
               <input type="text" className={cx('form-control')} placeholder="Search commands..." value={searchQuery} onChange={e => setSearchQuery(e.target.value)} style={{ paddingLeft: '2rem' }} />
            </div>
          </div>
          <div className={cx('saved-commands-list')}>
              {filteredCommands.map(c => (
                  <div key={c.id} className={cx('saved-command-item')}>
                      <div>
                          <div className={cx('cmd-name')}>{c.name}</div>
                          {c.description && <div style={{ fontSize: '0.8rem', color: '#64748b', marginBottom: '0.25rem', fontStyle: 'italic' }}>{c.description}</div>}
                          <div className={cx('cmd-meta')}>
                              CMD: <span className={cx('cmd-hex')}>0x{c.cmd.toString(16).toUpperCase().padStart(2,'0')}</span> | 
                              Data: <span className={cx('cmd-data')}>{JSON.stringify(c.payload)}</span>
                          </div>
                      </div>
                      <div style={{ display: 'flex', gap: '0.5rem' }}>
                          <button className={cx('btn', 'btn-secondary')} onClick={() => handleEditCommand(c)} style={{ padding: '0.5rem' }} title="Edit command">
                              <Edit2 size={16} color="#38bdf8" />
                          </button>
                          <button className={cx('btn', 'btn-secondary', 'btn-delete')} onClick={() => handleDeleteCommand(c.id)} style={{ padding: '0.5rem' }} title="Delete command">
                              <Trash2 size={16} />
                          </button>
                      </div>
                  </div>
              ))}
              {filteredCommands.length === 0 && <div className={cx('no-commands')}>No commands found.</div>}
          </div>
        </div>
      </div>
    </>
  );
};
