import React, { useState, useEffect } from 'react';
import { toast } from 'react-toastify';
import { commandApi } from '../api/commandApi';
import { useCommands } from '../hooks/useCommands';
import { useAutoResizeTextarea } from '../hooks/useAutoResizeTextarea';
import { Save, Plus, Code, Edit2, Search, Trash2, ArrowLeft, List } from 'lucide-react';
import { TxCommand, Payload, PayloadOption } from '../types';
import { PayloadFieldCard, FieldForm } from '../components/configure/PayloadFieldCard';
import { ConfirmDialog } from '../components/common/ConfirmDialog';
import { getErrorMessage } from '../utils/errorUtils';
import {
  MAX_COMMAND_ID,
  firstIssueMessage,
  normalizeCommandId,
  txCommandFormSchema,
} from '../validations/txCommand';
import classNames from 'classnames/bind';
import styles from '../assets/styles/CmdConfigPage.module.scss';

const cx = classNames.bind(styles);

const defaultField = (): FieldForm => ({ name: '', size: '1', description: '', type: 'INPUT', value: '', options: [] });

type View = 'list' | 'form';

const snapshotOf = (data: { idInput: string; name: string; description: string; fields: FieldForm[] }) =>
  JSON.stringify(data);

export const TxCommandPage: React.FC = () => {
  const { commands, fetchCommands } = useCommands();
  const [view, setView] = useState<View>('list');
  const [editingCommandId, setEditingCommandId] = useState<number | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [idInput, setIdInput] = useState('');
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const descriptionRef = useAutoResizeTextarea(description);
  const [fields, setFields] = useState<FieldForm[]>([defaultField()]);
  const [draggedFieldIndex, setDraggedFieldIndex] = useState<number | null>(null);
  const [dragOverIndex, setDragOverIndex] = useState<number | null>(null);
  const [initialSnapshot, setInitialSnapshot] = useState('');
  const [confirmBackOpen, setConfirmBackOpen] = useState(false);
  const [pendingDeleteId, setPendingDeleteId] = useState<number | null>(null);

  const cleanId = normalizeCommandId(idInput);

  useEffect(() => {
    fetchCommands();
  }, [fetchCommands]);

  const resetForm = () => {
    setEditingCommandId(null);
    setIdInput('');
    setName('');
    setDescription('');
    setFields([defaultField()]);
  };

  const isDirty = () => snapshotOf({ idInput, name, description, fields }) !== initialSnapshot;

  const handleAddNew = () => {
    resetForm();
    setInitialSnapshot(snapshotOf({ idInput: '', name: '', description: '', fields: [defaultField()] }));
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

  const handleSave = async () => {
    const parsed = txCommandFormSchema.safeParse({ name, idInput, fields });
    if (!parsed.success) {
      toast.warning(firstIssueMessage(parsed.error));
      return;
    }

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
      const id = parseInt(cleanId, 10);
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
      const loadedId = String(full.id);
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
      setIdInput(loadedId);
      setName(full.name);
      setDescription(loadedDescription);
      setFields(loadedFields);
      setInitialSnapshot(snapshotOf({ idInput: loadedId, name: full.name, description: loadedDescription, fields: loadedFields }));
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
    c.id.toString().includes(searchQuery.toLowerCase())
  );

  if (view === 'form') {
    return (
      <div className={cx('page-stack')}>
        <div className={cx('card')}>
          <div className={cx('card-header-row')}>
            <button
              className={cx('btn', 'btn-secondary', 'btn-icon')}
              onClick={handleBack}
              title="Back to list"
            >
              <ArrowLeft size={18} />
            </button>
            <h2 className={cx('card-title')}>
              <Code size={20} /> {editingCommandId ? 'Edit Custom Command' : 'New Custom Command'}
            </h2>
          </div>

          <div className={cx('form-row')}>
            <div className={cx('form-group', 'form-col')}>
              <label>Command Name</label>
              <input type="text" className={cx('form-control')} placeholder="Set Motor Speed" value={name} onChange={e => setName(e.target.value)} />
            </div>
            <div className={cx('form-group', 'form-col')}>
              <label>Command ID (Decimal, 0-{MAX_COMMAND_ID})</label>
              <input
                type="text"
                className={cx('form-control')}
                placeholder="26"
                value={idInput}
                onChange={e => setIdInput(e.target.value.replace(/[^0-9]/g, ''))}
                disabled={editingCommandId !== null}
                title={editingCommandId !== null ? 'ID cannot be changed after creation' : undefined}
              />
            </div>
          </div>

          <div className={cx('form-group')}>
            <label>Description (Optional)</label>
            <textarea
              ref={descriptionRef}
              className={cx('form-control', 'textarea-autosize')}
              placeholder="Enter command description..."
              value={description}
              onChange={e => setDescription(e.target.value)}
              rows={2}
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
              <div className={cx('list-empty', 'italic')}>
                No payload fields added. Command will have no data.
              </div>
            )}
            <button className={cx('btn', 'btn-dashed', 'btn-add-field')} onClick={handleAddField}>
              <Plus size={16} /> Add Field
            </button>
          </div>

          <div className={cx('form-actions')}>
            <button className={cx('btn', 'btn-primary', 'btn-save-command')} onClick={handleSave}>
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
    <div className={cx('page-stack', 'full')}>
      <div className={cx('card', 'commands-panel-card')}>
        <div className={cx('card-header-row', 'spread')}>
          <h2 className={cx('card-title')}><List size={20} /> Commands</h2>
          <div className={cx('card-header-actions')}>
            <div className={cx('search-wrap', 'search-wrap-header')}>
              <Search size={16} className={cx('search-icon')} />
              <input type="text" className={cx('form-control')} placeholder="Search commands..." value={searchQuery} onChange={e => setSearchQuery(e.target.value)} />
            </div>
            <button className={cx('btn', 'btn-primary', 'btn-add-command')} onClick={handleAddNew}>
              <Plus size={16} /> Add Command
            </button>
          </div>
        </div>
        <div className={cx('saved-commands-list')}>
          {filteredCommands.map(c => (
            <div key={c.id} className={cx('saved-command-item')}>
              <div>
                <div className={cx('cmd-name')}>{c.name}</div>
                {c.description && <div className={cx('cmd-desc')}>{c.description}</div>}
                <div className={cx('cmd-meta')}>
                  ID: <span className={cx('cmd-hex')}>{c.id}</span>
                </div>
              </div>
              <div className={cx('item-actions')}>
                <button className={cx('btn', 'btn-secondary', 'btn-icon-sm')} onClick={() => handleEditCommand(c)} title="Edit command">
                  <Edit2 size={16} />
                </button>
                <button className={cx('btn', 'btn-secondary', 'btn-delete')} onClick={() => setPendingDeleteId(c.id)} title="Delete command">
                  <Trash2 size={16} />
                </button>
              </div>
            </div>
          ))}
          {filteredCommands.length === 0 && <div className={cx('list-empty')}>No commands found.</div>}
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
