import React, { useState, useEffect } from 'react';
import { toast } from 'react-toastify';
import { commandApi } from '../../api/commandApi';
import { useCommands } from '../../hooks/useCommands';
import { useAutoResizeTextarea } from '../../hooks/useAutoResizeTextarea';
import { Save, Plus, Code, Edit2, Search, Trash2, ArrowLeft, List } from 'lucide-react';
import { TxCommand, Payload, PayloadOption } from '../../types';
import { PayloadFieldCard, FieldForm } from './PayloadFieldCard';
import { ConfirmDialog } from '../common/ConfirmDialog';
import { maxValueForSize, toHexString } from '../../utils/hexUtils';
import { getErrorMessage } from '../../utils/errorUtils';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/CmdConfigPage.module.scss';

const cx = classNames.bind(styles);

const isDecimal = (v: string) => /^[0-9]+$/.test(v);

const defaultField = (): FieldForm => ({ name: '', size: '1', description: '', type: 'INPUT', value: '', options: [] });

type View = 'list' | 'form';

const snapshotOf = (data: { idHex: string; name: string; description: string; fields: FieldForm[] }) =>
  JSON.stringify(data);

export const SendingCommandConfig: React.FC = () => {
  const { commands, fetchCommands } = useCommands();
  const [view, setView] = useState<View>('list');
  const [editingCommandId, setEditingCommandId] = useState<number | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [idHex, setIdHex] = useState('');
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const descriptionRef = useAutoResizeTextarea(description);
  const [fields, setFields] = useState<FieldForm[]>([defaultField()]);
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

  const validateFields = (): string | null => {
    for (const f of fields) {
      if (!f.name.trim()) return 'Every payload field must have a Name.';
      const size = parseInt(f.size, 10);
      if (!Number.isInteger(size) || size < 1) return `Field "${f.name || '(unnamed)'}" must have Size >= 1.`;
      const max = maxValueForSize(size);

      if (f.type === 'SELECT') {
        if (f.options.length === 0) return `Field "${f.name}" is type SELECT but has no options.`;
        const seenValues = new Set<number>();
        for (const o of f.options) {
          if (!o.name.trim()) return `Field "${f.name}" has an option with empty Name.`;
          if (!isDecimal(o.value)) return `Option "${o.name}" in field "${f.name}" must be a decimal number.`;
          const val = parseInt(o.value, 10);
          if (val > max) return `Option "${o.name}" in field "${f.name}" exceeds max value ${max} for size ${size}.`;
          if (seenValues.has(val)) return `Option "${o.name}" in field "${f.name}" has a duplicate value ${val}. Option values must be unique within a field.`;
          seenValues.add(val);
        }
      } else if (f.type === 'INPUT' && f.value.trim() !== '') {
        if (!isDecimal(f.value)) return `Default value of field "${f.name}" must be a decimal number.`;
        if (parseInt(f.value, 10) > max) return `Default value of field "${f.name}" exceeds max value ${max} for size ${size}.`;
      }
    }
    return null;
  };

  const handleSave = async () => {
    if (!name.trim()) { toast.warning('Please enter a Command Name.'); return; }
    if (!isValidId) { toast.warning('Invalid Command ID (must be 1-2 Hex characters).'); return; }

    const fieldError = validateFields();
    if (fieldError) { toast.warning(fieldError); return; }

    const payloads: Payload[] = fields.map((f, idx) => ({
      ...(f.id ? { id: f.id } : {}),
      name: f.name,
      sequence: idx + 1,
      size: parseInt(f.size, 10),
      description: f.description || null,
      type: f.type,
      value: f.type === 'INPUT' && f.value.trim() !== '' ? f.value.trim() : null,
      options: f.type === 'SELECT'
        ? f.options.map((o): PayloadOption => ({ ...(o.id ? { id: o.id } : {}), name: o.name, value: o.value }))
        : [],
    }));

    try {
      const id = parseInt(cleanIdHex, 16);
      if (editingCommandId) {
        await commandApi.updateCommand(editingCommandId, { id: editingCommandId, name, description: description || null, payloads });
        toast.success('Command updated successfully!');
      } else {
        await commandApi.createCommand({ id, name, description: description || null, payloads });
        toast.success('Command saved successfully!');
      }
      fetchCommands();
      resetForm();
      setView('list');
    } catch (err) {
      toast.error(getErrorMessage(err, editingCommandId ? 'Error updating command.' : 'Error saving command.'));
    }
  };

  const handleEditCommand = async (c: TxCommand) => {
    try {
      const res = await commandApi.getCommand(c.id);
      const full = res.data;
      const loadedIdHex = toHexString(full.id, 2);
      const loadedDescription = full.description || '';
      const sorted = [...full.payloads].sort((a, b) => a.sequence - b.sequence);
      const loadedFields = sorted.map((p): FieldForm => ({
        id: p.id,
        name: p.name,
        size: String(p.size),
        description: p.description || '',
        type: p.type,
        value: p.value || '',
        options: p.options.map(o => ({ id: o.id, name: o.name, value: o.value })),
      }));

      setEditingCommandId(full.id);
      setIdHex(loadedIdHex);
      setName(full.name);
      setDescription(loadedDescription);
      setFields(loadedFields);
      setInitialSnapshot(snapshotOf({ idHex: loadedIdHex, name: full.name, description: loadedDescription, fields: loadedFields }));
      setView('form');
    } catch (err) {
      toast.error(getErrorMessage(err, 'Failed to load command details.'));
    }
  };

  const updateFieldAt = (index: number, patch: Partial<FieldForm>) => {
    const nf = [...fields];
    nf[index] = { ...nf[index], ...patch };
    setFields(nf);
  };

  const handleAddField = () => {
    setFields([...fields, { name: '', size: '1', description: '', type: 'INPUT', value: '', options: [] }]);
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
      await commandApi.deleteCommand(pendingDeleteId);
      toast.success('Command deleted successfully!');
      fetchCommands();
    } catch (err) {
      toast.error(getErrorMessage(err, 'Error deleting command.'));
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
              <Code size={20} /> {editingCommandId ? 'Edit Custom Command' : 'New Custom Command'}
            </h2>
          </div>

          <div className={cx('form-row')}>
            <div className={cx('form-group', 'form-col')}>
              <label>Command Name</label>
              <input type="text" className={cx('form-control')} placeholder="Set Motor Speed" value={name} onChange={e => setName(e.target.value)} />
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
              <PayloadFieldCard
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
          <h2 className={cx('card-title')} style={{ marginBottom: 0 }}><List size={20} /> Commands</h2>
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
        title="Delete command?"
        message={`"${commands.find(c => c.id === pendingDeleteId)?.name ?? ''}" and its payload fields will be permanently deleted.`}
        confirmLabel="Delete"
        danger
        onConfirm={handleDeleteCommand}
        onCancel={() => setPendingDeleteId(null)}
      />
    </div>
  );
};
