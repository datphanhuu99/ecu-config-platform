import React, { useState, useEffect } from 'react';
import { toast } from 'react-toastify';
import { rxCommandApi } from '../api/rxCommandApi';
import { useRxCommands } from '../hooks/useRxCommands';
import { useAutoResizeTextarea } from '../hooks/useAutoResizeTextarea';
import { Save, Plus, Code, Edit2, Search, Trash2, ArrowLeft, List } from 'lucide-react';
import { RxCommand, RxPayload, RxPayloadOption, RxPayloadOptionBit } from '../types';
import { RxPayloadFieldCard, RxFieldForm } from '../components/configure/RxPayloadFieldCard';
import { RxOptionForm, bitCapacityOf, lengthOf, startBitsOf } from '../components/configure/RxPayloadOptionRow';
import { ConfirmDialog } from '../components/common/ConfirmDialog';
import { toHexString } from '../utils/hexUtils';
import { getErrorMessage } from '../utils/errorUtils';
import classNames from 'classnames/bind';
import styles from '../assets/styles/CmdConfigPage.module.scss';

const cx = classNames.bind(styles);

const defaultField = (): RxFieldForm => ({ name: '', description: '', type: 'INPUT', size: '1', options: [] });

type View = 'list' | 'form';

const snapshotOf = (data: { idHex: string; name: string; description: string; fields: RxFieldForm[] }) =>
  JSON.stringify(data);

export const RxCommandPage: React.FC = () => {
  const { commands, fetchCommands } = useRxCommands();
  const [view, setView] = useState<View>('list');
  const [editingCommandId, setEditingCommandId] = useState<number | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [idHex, setIdHex] = useState('');
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const descriptionRef = useAutoResizeTextarea(description);
  const [fields, setFields] = useState<RxFieldForm[]>([defaultField()]);
  const [draggedFieldIndex, setDraggedFieldIndex] = useState<number | null>(null);
  const [dragOverIndex, setDragOverIndex] = useState<number | null>(null);
  const [initialSnapshot, setInitialSnapshot] = useState('');
  const [confirmBackOpen, setConfirmBackOpen] = useState(false);
  const [pendingDeleteId, setPendingDeleteId] = useState<number | null>(null);

  const cleanIdHex = idHex.replace(/\s+/g, '');
  const isValidId = cleanIdHex !== '' && /^[0-9A-Fa-f]{1,2}$/.test(cleanIdHex);

  useEffect(() => {
    fetchCommands();
  }, [fetchCommands]);

  const resetForm = () => {
    setEditingCommandId(null);
    setIdHex('');
    setName('');
    setDescription('');
    setFields([defaultField()]);
  };

  const isDirty = () => snapshotOf({ idHex, name, description, fields }) !== initialSnapshot;

  const handleAddNew = () => {
    resetForm();
    setInitialSnapshot(snapshotOf({ idHex: '', name: '', description: '', fields: [defaultField()] }));
    setView('form');
  };

  const goBackToList = () => {
    resetForm();
    setConfirmBackOpen(false);
    setView('list');
  };

  const handleBack = () => {
    if (isDirty()) {
      setConfirmBackOpen(true);
      return;
    }
    goBackToList();
  };

  const isValidSize = (raw: string) => {
    const size = parseInt(raw, 10);
    return Number.isInteger(size) && size >= 1;
  };

  const validateBits = (option: RxOptionForm, fieldName: string): string | null => {
    if (!option.bitMode) return null;
    if (option.bits.length === 0) return `Option "${option.name}" in field "${fieldName}" has bits enabled but no bit field.`;

    const capacity = bitCapacityOf(option.size);
    const starts = startBitsOf(option.bits);
    const seenNames = new Set<string>();

    for (const [i, b] of option.bits.entries()) {
      if (!b.name.trim()) return `Option "${option.name}" in field "${fieldName}" has a bit field with empty Name.`;
      const key = b.name.trim().toLowerCase();
      if (seenNames.has(key)) return `Bit "${b.name}" in option "${option.name}" is duplicated. Bit names must be unique within an option.`;
      seenNames.add(key);

      const length = lengthOf(b);
      if (length < 1) return `Bit "${b.name}" in option "${option.name}" must have Length >= 1.`;
      if (starts[i] + length > capacity) return `Bit "${b.name}" in option "${option.name}" exceeds ${capacity} bits (${option.size} byte(s)).`;
    }
    return null;
  };

  const validateFields = (): string | null => {
    for (const f of fields) {
      if (!f.name.trim()) return 'Every payload field must have a Name.';

      if (f.type === 'SELECT') {
        if (f.options.length === 0) return `Field "${f.name}" is type SELECT but has no options.`;
        const seenNames = new Set<string>();
        for (const o of f.options) {
          if (!o.name.trim()) return `Field "${f.name}" has an option with empty Name.`;
          if (!isValidSize(o.size)) return `Option "${o.name}" in field "${f.name}" must have Size >= 1.`;
          const key = o.name.trim().toLowerCase();
          if (seenNames.has(key)) return `Option "${o.name}" in field "${f.name}" is duplicated. Option names must be unique within a field.`;
          seenNames.add(key);

          const bitError = validateBits(o, f.name);
          if (bitError) return bitError;
        }
      } else if (!isValidSize(f.size)) {
        return `Field "${f.name}" must have Size >= 1.`;
      }
    }
    return null;
  };

  const handleSave = async () => {
    if (!name.trim()) { toast.warning('Please enter a Command Name.'); return; }
    if (!isValidId) { toast.warning('Invalid Command ID (must be 1-2 Hex characters).'); return; }

    const fieldError = validateFields();
    if (fieldError) { toast.warning(fieldError); return; }

    const payloads: RxPayload[] = fields.map((f, idx) => ({
      ...(f.id ? { id: f.id } : {}),
      name: f.name,
      sequence: idx + 1,
      description: f.description || null,
      type: f.type,
      size: f.type === 'INPUT' ? parseInt(f.size, 10) : null,
      options: f.type === 'SELECT'
        ? f.options.map((o): RxPayloadOption => {
            const starts = startBitsOf(o.bits);
            return {
              ...(o.id ? { id: o.id } : {}),
              name: o.name,
              size: parseInt(o.size, 10),
              bits: o.bitMode
                ? o.bits.map((b, bi): RxPayloadOptionBit => ({ ...(b.id ? { id: b.id } : {}), name: b.name, start_bit: starts[bi], length: lengthOf(b) }))
                : [],
            };
          })
        : [],
    }));

    try {
      const id = parseInt(cleanIdHex, 16);
      if (editingCommandId) {
        await rxCommandApi.updateCommand(editingCommandId, { id: editingCommandId, name, description: description || null, payloads });
        toast.success('RX command updated successfully!');
      } else {
        await rxCommandApi.createCommand({ id, name, description: description || null, payloads });
        toast.success('RX command saved successfully!');
      }
      fetchCommands();
      resetForm();
      setView('list');
    } catch (err) {
      toast.error(getErrorMessage(err, editingCommandId ? 'Error updating RX command.' : 'Error saving RX command.'));
    }
  };

  const handleEditCommand = async (c: RxCommand) => {
    try {
      const res = await rxCommandApi.getCommand(c.id);
      const full = res.data;
      const loadedIdHex = toHexString(full.id, 2);
      const loadedDescription = full.description || '';
      const sorted = [...full.payloads].sort((a, b) => a.sequence - b.sequence);
      const loadedFields = sorted.map((p): RxFieldForm => ({
        id: p.id,
        name: p.name,
        description: p.description || '',
        type: p.type,
        size: p.size != null ? String(p.size) : '1',
        options: p.options.map((o): RxOptionForm => ({
          id: o.id,
          name: o.name,
          size: String(o.size),
          bitMode: o.bits.length > 0,
          bits: [...o.bits]
            .sort((a, b) => a.start_bit - b.start_bit)
            .map(b => ({ id: b.id, name: b.name, length: String(b.length) })),
        })),
      }));

      setEditingCommandId(full.id);
      setIdHex(loadedIdHex);
      setName(full.name);
      setDescription(loadedDescription);
      setFields(loadedFields);
      setInitialSnapshot(snapshotOf({ idHex: loadedIdHex, name: full.name, description: loadedDescription, fields: loadedFields }));
      setView('form');
    } catch (err) {
      toast.error(getErrorMessage(err, 'Failed to load RX command details.'));
    }
  };

  const updateFieldAt = (index: number, patch: Partial<RxFieldForm>) => {
    const nf = [...fields];
    nf[index] = { ...nf[index], ...patch };
    setFields(nf);
  };

  const handleAddField = () => {
    setFields([...fields, defaultField()]);
  };

  const handleRemoveField = (index: number) => {
    const nf = [...fields];
    nf.splice(index, 1);
    setFields(nf);
  };

  const handleDragStart = (index: number) => {
    setDraggedFieldIndex(index);
  };

  const handleDragEnter = (index: number) => {
    if (draggedFieldIndex !== null) {
      setDragOverIndex(index);
    }
  };

  const handleDragLeave = () => {
    setDragOverIndex(null);
  };

  const handleDrop = (targetIndex: number) => {
    if (draggedFieldIndex === null || draggedFieldIndex === targetIndex) {
      setDraggedFieldIndex(null);
      setDragOverIndex(null);
      return;
    }
    const nf = [...fields];
    const [draggedField] = nf.splice(draggedFieldIndex, 1);
    let insertIndex = draggedFieldIndex < targetIndex ? targetIndex - 1 : targetIndex;
    // If dragging down to the end, append to end
    if (draggedFieldIndex < targetIndex && targetIndex === fields.length - 1) {
      insertIndex = nf.length;
    }
    nf.splice(insertIndex, 0, draggedField);
    setFields(nf);
    setDraggedFieldIndex(null);
    setDragOverIndex(null);
  };

  const handleDeleteCommand = async () => {
    if (pendingDeleteId === null) return;
    try {
      await rxCommandApi.deleteCommand(pendingDeleteId);
      toast.success('RX command deleted successfully!');
      fetchCommands();
    } catch (err) {
      toast.error(getErrorMessage(err, 'Error deleting RX command.'));
    } finally {
      setPendingDeleteId(null);
    }
  };

  const filteredCommands = commands.filter(c =>
    c.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    c.id.toString(16).toLowerCase().includes(searchQuery.toLowerCase())
  );

  if (view === 'form') {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
        <div className={cx('card')}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.25rem' }}>
            <button
              className={cx('btn', 'btn-secondary')}
              onClick={handleBack}
              style={{ padding: '0.5rem', height: '36px', width: '36px' }}
              title="Back to list"
            >
              <ArrowLeft size={18} />
            </button>
            <h2 className={cx('card-title')} style={{ marginBottom: 0 }}>
              <Code size={20} /> {editingCommandId ? 'Edit RX Command' : 'New RX Command'}
            </h2>
          </div>

          <div className={cx('form-row')}>
            <div className={cx('form-group', 'form-col')}>
              <label>Command Name</label>
              <input type="text" className={cx('form-control')} placeholder="Motor Status Report" value={name} onChange={e => setName(e.target.value)} />
            </div>
            <div className={cx('form-group', 'form-col')}>
              <label>Command ID (Hex, 0x)</label>
              <input
                type="text"
                className={cx('form-control')}
                placeholder="1A"
                value={idHex}
                onChange={e => setIdHex(e.target.value)}
                disabled={editingCommandId !== null}
                title={editingCommandId !== null ? 'ID cannot be changed after creation' : undefined}
              />
            </div>
          </div>

          <div className={cx('form-group')}>
            <label>Description (Optional)</label>
            <textarea
              ref={descriptionRef}
              className={cx('form-control')}
              placeholder="Enter command description..."
              value={description}
              onChange={e => setDescription(e.target.value)}
              rows={2}
              style={{ resize: 'none', minHeight: '60px', overflow: 'hidden' }}
            />
          </div>

          <label className={cx('payload-label')}>Payload Fields</label>
          <div className={cx('payload-container')}>
            {fields.map((f, i) => (
              <RxPayloadFieldCard
                key={i}
                field={f}
                index={i}
                onChange={patch => updateFieldAt(i, patch)}
                onRemove={() => handleRemoveField(i)}
                onDragStart={handleDragStart}
                onDragEnter={handleDragEnter}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                isDragging={draggedFieldIndex === i}
                isDragOver={dragOverIndex === i}
              />
            ))}
            {fields.length === 0 && (
              <div style={{ color: 'var(--muted)', fontStyle: 'italic', padding: '0.5rem 0', textAlign: 'center' }}>
                No payload fields added. Command will have no data.
              </div>
            )}
            <button className={cx('btn', 'btn-dashed', 'btn-add-field')} onClick={handleAddField}>
              <Plus size={16} /> Add Field
            </button>
          </div>

          <div style={{ display: 'flex', gap: '1rem', marginTop: '1.25rem' }}>
            <button className={cx('btn', 'btn-primary')} onClick={handleSave} style={{ flex: 1 }}>
              <Save size={18} /> {editingCommandId ? 'Update Command' : 'Save Command'}
            </button>
          </div>
        </div>

        <ConfirmDialog
          open={confirmBackOpen}
          title="Discard changes?"
          message="You have unsaved changes. Going back will discard them."
          confirmLabel="Discard"
          cancelLabel="Keep editing"
          danger
          onConfirm={goBackToList}
          onCancel={() => setConfirmBackOpen(false)}
        />
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem', height: '100%' }}>
      <div className={cx('card', 'commands-panel-card')}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem' }}>
          <h2 className={cx('card-title')} style={{ marginBottom: 0 }}><List size={20} /> RX Commands</h2>
          <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
            <div style={{ position: 'relative', width: '250px' }}>
              <Search size={16} style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: 'var(--muted)' }} />
              <input type="text" className={cx('form-control')} placeholder="Search commands..." value={searchQuery} onChange={e => setSearchQuery(e.target.value)} style={{ paddingLeft: '2rem' }} />
            </div>
            <button className={cx('btn', 'btn-primary')} onClick={handleAddNew} style={{ whiteSpace: 'nowrap' }}>
              <Plus size={16} /> Add Command
            </button>
          </div>
        </div>
        <div className={cx('saved-commands-list')}>
          {filteredCommands.map(c => (
            <div key={c.id} className={cx('saved-command-item')}>
              <div>
                <div className={cx('cmd-name')}>{c.name}</div>
                {c.description && <div style={{ fontSize: '0.8rem', color: 'var(--muted)', marginBottom: '0.25rem', fontStyle: 'italic' }}>{c.description}</div>}
                <div className={cx('cmd-meta')}>
                  ID: <span className={cx('cmd-hex')}>0x{toHexString(c.id, 2)}</span>
                </div>
              </div>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <button className={cx('btn', 'btn-secondary')} onClick={() => handleEditCommand(c)} style={{ padding: '0.5rem' }} title="Edit command">
                  <Edit2 size={16} />
                </button>
                <button className={cx('btn', 'btn-secondary', 'btn-delete')} onClick={() => setPendingDeleteId(c.id)} style={{ padding: '0.5rem' }} title="Delete command">
                  <Trash2 size={16} />
                </button>
              </div>
            </div>
          ))}
          {filteredCommands.length === 0 && <div className={cx('no-commands')}>No commands found.</div>}
        </div>
      </div>

      <ConfirmDialog
        open={pendingDeleteId !== null}
        title="Delete RX command?"
        message={`"${commands.find(c => c.id === pendingDeleteId)?.name ?? ''}" and its payload fields will be permanently deleted.`}
        confirmLabel="Delete"
        danger
        onConfirm={handleDeleteCommand}
        onCancel={() => setPendingDeleteId(null)}
      />
    </div>
  );
};
