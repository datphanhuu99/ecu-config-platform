import React, { useState, useEffect, useMemo } from 'react';
import { toast } from 'react-toastify';
import { commandApi } from '../api/commandApi';
import { useCommands } from '../hooks/useCommands';
import { useAutoResizeTextarea } from '../hooks/useAutoResizeTextarea';
import { Save, Plus, Code, Edit2, Search, Trash2, ArrowLeft, List, X, Copy } from 'lucide-react';
import { TxCommand, TxPayload, TxPayloadOption } from '../types';
import { PayloadFieldCard, FieldForm } from '../components/configure/PayloadFieldCard';
import { ConfirmDialog } from '../components/common/ConfirmDialog';
import { Checkbox } from '../components/common/Checkbox';
import { HexDecTriggerButton } from '../components/common/HexDecTriggerButton';
import { useMultiSelect } from '../hooks/useMultiSelect';
import { useResizableColumn } from '../hooks/useResizableColumn';
import { useTags } from '../hooks/useTags';
import { TagInput } from '../components/common/TagInput';
import { TagsCell } from '../components/common/TagsCell';
import { getErrorMessage } from '../utils/errorUtils';
import { toHexString } from '../utils/hexUtils';
import { firstIssueMessage, txCommandFormSchema } from '../validations/txCommand';
import { MAX_OPCODE, normalizeOpcode } from '../validations/opcode';
import classNames from 'classnames/bind';
import styles from '../assets/styles/CmdConfigPage.module.scss';

const cx = classNames.bind(styles);

const defaultField = (): FieldForm => ({ name: '', size: '1', description: '', type: 'INPUT', value: '', options: [] });

type View = 'list' | 'form';

// Drag-resize caps for the Name/Description table columns.
const NAME_COL = { initial: 440, min: 120, max: 660 };
const DESC_COL = { initial: 440, min: 140, max: 680 };

const snapshotOf = (data: { opcode: string; name: string; description: string; tags: string; fields: FieldForm[] }) =>
  JSON.stringify(data);

export const TxCommandPage: React.FC = () => {
  const { commands, fetchCommands } = useCommands();
  const { tags: knownTags, fetchTags } = useTags();
  const [view, setView] = useState<View>('list');
  const [editingCommandId, setEditingCommandId] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [tagFilter, setTagFilter] = useState<Set<string>>(() => new Set());
  const [tagSearchQuery, setTagSearchQuery] = useState('');
  const [opcode, setOpcode] = useState('');
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [tags, setTags] = useState('');
  const descriptionRef = useAutoResizeTextarea(description);
  const [fields, setFields] = useState<FieldForm[]>([defaultField()]);
  const [draggedFieldIndex, setDraggedFieldIndex] = useState<number | null>(null);
  const [dragOverIndex, setDragOverIndex] = useState<number | null>(null);
  const [initialSnapshot, setInitialSnapshot] = useState('');
  const [confirmBackOpen, setConfirmBackOpen] = useState(false);
  const [pendingDeleteId, setPendingDeleteId] = useState<string | null>(null);
  const [bulkDeleteOpen, setBulkDeleteOpen] = useState(false);
  const selection = useMultiSelect(commands, c => c.id);
  const nameCol = useResizableColumn(NAME_COL);
  const descCol = useResizableColumn(DESC_COL);
  const columnWidthStyle = {
    '--cmd-name-col-w': `${nameCol.width}px`,
    '--cmd-desc-col-w': `${descCol.width}px`,
  } as React.CSSProperties;

  const cleanOpcode = normalizeOpcode(opcode);

  useEffect(() => {
    fetchCommands();
    fetchTags();
  }, [fetchCommands, fetchTags]);

  const resetForm = () => {
    setEditingCommandId(null);
    setOpcode('');
    setName('');
    setDescription('');
    setTags('');
    setFields([defaultField()]);
  };

  const isDirty = () => snapshotOf({ opcode, name, description, tags, fields }) !== initialSnapshot;

  const handleAddNew = () => {
    resetForm();
    setInitialSnapshot(snapshotOf({ opcode: '', name: '', description: '', tags: '', fields: [defaultField()] }));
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
    const parsed = txCommandFormSchema.safeParse({ name, opcode, fields });
    if (!parsed.success) {
      toast.warning(firstIssueMessage(parsed.error));
      return;
    }

    const payloads: TxPayload[] = fields.map((f, idx) => ({
      ...(f.id ? { id: f.id } : {}),
      name: f.name,
      sequence: idx + 1,
      size: parseInt(f.size, 10),
      description: f.description || null,
      type: f.type,
      value: f.type === 'INPUT' && f.value.trim() !== '' ? f.value.trim() : null,
      options: f.type === 'SELECT'
        ? f.options.map((o): TxPayloadOption => ({ ...(o.id ? { id: o.id } : {}), name: o.name, value: o.value }))
        : [],
    }));

    try {
      const parsedOpcode = parseInt(cleanOpcode, 10);
      if (editingCommandId !== null) {
        await commandApi.updateCommand(editingCommandId, { opcode: parsedOpcode, name, description: description || null, tags: tags || null, payloads });
        toast.success('Command updated successfully!');
      } else {
        await commandApi.createCommand({ opcode: parsedOpcode, name, description: description || null, tags: tags || null, payloads });
        toast.success('Command saved successfully!');
      }
      fetchCommands();
      fetchTags();
      resetForm();
      setView('list');
    } catch (err) {
      toast.error(getErrorMessage(err, editingCommandId !== null ? 'Error updating command.' : 'Error saving command.'));
    }
  };

  const handleEditCommand = async (c: TxCommand) => {
    try {
      const res = await commandApi.getCommand(c.id);
      const full = res.data;
      const loadedOpcode = String(full.opcode);
      const loadedDescription = full.description || '';
      const loadedTags = full.tags || '';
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
      setOpcode(loadedOpcode);
      setName(full.name);
      setDescription(loadedDescription);
      setTags(loadedTags);
      setFields(loadedFields);
      setInitialSnapshot(snapshotOf({ opcode: loadedOpcode, name: full.name, description: loadedDescription, tags: loadedTags, fields: loadedFields }));
      setView('form');
    } catch (err) {
      toast.error(getErrorMessage(err, 'Failed to load command details.'));
    }
  };

  /** Opens the New Command form pre-filled from `c`, opcode left blank —
   * each opcode must be unique, so the user picks a free one rather than
   * risking an auto-picked one colliding. */
  const handleDuplicateCommand = async (c: TxCommand) => {
    try {
      const res = await commandApi.getCommand(c.id);
      const full = res.data;
      const duplicatedName = `${full.name} (Copy)`;
      const duplicatedDescription = full.description || '';
      const duplicatedTags = full.tags || '';
      const sorted = [...full.payloads].sort((a, b) => a.sequence - b.sequence);
      const duplicatedFields: FieldForm[] = sorted.map(p => ({
        name: p.name,
        size: String(p.size),
        description: p.description || '',
        type: p.type,
        value: p.value || '',
        options: p.options.map(o => ({ name: o.name, value: o.value })),
      }));
      const fieldsToLoad = duplicatedFields.length > 0 ? duplicatedFields : [defaultField()];

      setEditingCommandId(null);
      setOpcode('');
      setName(duplicatedName);
      setDescription(duplicatedDescription);
      setTags(duplicatedTags);
      setFields(fieldsToLoad);
      setInitialSnapshot(snapshotOf({ opcode: '', name: duplicatedName, description: duplicatedDescription, tags: duplicatedTags, fields: fieldsToLoad }));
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

  const handleBulkDelete = async () => {
    const ids = [...selection.selected];
    setBulkDeleteOpen(false);
    if (ids.length === 0) return;
    try {
      await commandApi.deleteCommands(ids);
      toast.success(`Deleted ${ids.length} command${ids.length > 1 ? 's' : ''}.`);
      selection.clear();
    } catch (err) {
      toast.error(getErrorMessage(err, 'Error deleting selected commands.'));
    } finally {
      // Refetch either way: on a 404 the list was stale and the user needs the fresh one.
      fetchCommands();
    }
  };

  const toggleTagFilter = (tag: string) => {
    setTagFilter(prev => {
      const next = new Set(prev);
      if (next.has(tag)) next.delete(tag);
      else next.add(tag);
      return next;
    });
  };

  const topTags = useMemo(() => {
    const counts = new Map<string, number>();
    commands.forEach(c => {
      (c.tags ? c.tags.split(',').filter(Boolean) : []).forEach(t => {
        counts.set(t, (counts.get(t) || 0) + 1);
      });
    });
    return [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 3).map(([tag]) => tag);
  }, [commands]);

  const tagSearchResults = tagSearchQuery.trim()
    ? knownTags.filter(t => t.includes(tagSearchQuery.trim().toLowerCase()) && !tagFilter.has(t))
    : [];

  const filteredCommands = commands.filter(c => {
    const matchesSearch = c.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.opcode.toString().includes(searchQuery.toLowerCase()) ||
      toHexString(c.opcode, 2).toLowerCase().includes(searchQuery.toLowerCase().replace(/^0x/, ''));
    if (!matchesSearch) return false;
    if (tagFilter.size === 0) return true;
    const cmdTags = c.tags ? c.tags.split(',') : [];
    return cmdTags.some(t => tagFilter.has(t));
  });
  const filteredIds = filteredCommands.map(c => c.id);
  const headerSelectionState = selection.selectionState(filteredIds);
  const selectedCommands = commands.filter(c => selection.selected.has(c.id));
  const bulkDeleteMessage = selectedCommands.length <= 5
    ? `"${selectedCommands.map(c => c.name).join('", "')}" and their payload fields will be permanently deleted, including any hidden by the current search.`
    : `${selectedCommands.length} selected commands and their payload fields will be permanently deleted, including any hidden by the current search.`;

  const handleListKeyDown = (e: React.KeyboardEvent) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'a') {
      e.preventDefault();
      selection.selectAll(filteredIds);
    } else if (e.key === 'Escape') {
      selection.clear();
    }
  };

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
              <Code size={20} /> {editingCommandId !== null ? 'Edit Custom Command' : 'New Custom Command'}
            </h2>
          </div>

          <div className={cx('form-row')}>
            <div className={cx('form-group', 'form-col')}>
              <label>Command Name</label>
              <input type="text" className={cx('form-control')} placeholder="Set Motor Speed" value={name} onChange={e => setName(e.target.value)} />
            </div>
            <div className={cx('form-group', 'form-col')}>
              <div className={cx('label-row')}>
                <label>Opcode (Decimal, 0-{MAX_OPCODE})</label>
                <HexDecTriggerButton
                  value={cleanOpcode ? parseInt(cleanOpcode, 10) : undefined}
                  label="Opcode"
                  onApply={v => setOpcode(v)}
                />
              </div>
              <input
                type="text"
                className={cx('form-control')}
                placeholder="26"
                value={opcode}
                onChange={e => setOpcode(e.target.value.replace(/[^0-9]/g, ''))}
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

          <div className={cx('form-group')}>
            <label>Tags (Optional)</label>
            <TagInput value={tags} onChange={setTags} suggestions={knownTags} placeholder="Type or pick a tag..." />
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
              <Save size={18} /> {editingCommandId !== null ? 'Update Command' : 'Save Command'}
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
          <h2 className={cx('card-title')}><List size={20} /> TX Commands</h2>
          {selection.selected.size > 0 ? (
            <div className={cx('card-header-actions', 'bulk-header-actions')}>
              <span className={cx('bulk-count')}>{selection.selected.size} selected</span>
              <button className={cx('btn', 'btn-secondary', 'btn-bulk-delete')} onClick={() => setBulkDeleteOpen(true)}>
                <Trash2 size={16} /> Delete
              </button>
              <button className={cx('btn', 'btn-secondary', 'btn-icon-sm')} onClick={selection.clear} title="Clear selection" aria-label="Clear selection">
                <X size={16} />
              </button>
            </div>
          ) : (
            <div className={cx('card-header-actions')}>
              <div className={cx('search-wrap', 'search-wrap-header')}>
                <Search size={16} className={cx('search-icon')} />
                <input type="text" className={cx('form-control')} placeholder="Search commands..." value={searchQuery} onChange={e => setSearchQuery(e.target.value)} />
              </div>
              <button className={cx('btn', 'btn-primary', 'btn-add-command')} onClick={handleAddNew}>
                <Plus size={16} /> Add Command
              </button>
            </div>
          )}
        </div>

        {knownTags.length > 0 && (
          <div className={cx('tag-filter-bar')}>
            <span className={cx('tag-filter-label')}>Filter by tag:</span>
            {topTags.map(tag => (
              <button
                key={tag}
                type="button"
                className={cx('tag-filter-chip', { active: tagFilter.has(tag) })}
                onClick={() => toggleTagFilter(tag)}
              >
                {tag}
              </button>
            ))}
            {[...tagFilter].filter(tag => !topTags.includes(tag)).map(tag => (
              <button key={tag} type="button" className={cx('tag-filter-chip', 'active')} onClick={() => toggleTagFilter(tag)}>
                {tag}
              </button>
            ))}
            <div className={cx('tag-filter-search')}>
              <input
                type="text"
                className={cx('tag-filter-search-input')}
                placeholder="Search tag..."
                value={tagSearchQuery}
                onChange={e => setTagSearchQuery(e.target.value)}
              />
              {tagSearchResults.length > 0 && (
                <ul className={cx('tag-filter-search-results')}>
                  {tagSearchResults.map(tag => (
                    <li key={tag}>
                      <button type="button" onClick={() => { toggleTagFilter(tag); setTagSearchQuery(''); }}>
                        {tag}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            {tagFilter.size > 0 && (
              <button
                type="button"
                className={cx('tag-filter-clear')}
                onClick={() => { setTagFilter(new Set()); setTagSearchQuery(''); }}
              >
                Clear
              </button>
            )}
          </div>
        )}

        <div
          className={cx('cmd-table', { 'has-selection': selection.selected.size > 0 })}
          onKeyDown={handleListKeyDown}
        >
          <div className={cx('cmd-table-scroll')}>
            <div className={cx('cmd-table-header', 'with-tags')} style={columnWidthStyle}>
              <span className={cx('cmd-table-checkbox-cell')}>
                <Checkbox
                  checked={headerSelectionState === 'all'}
                  indeterminate={headerSelectionState === 'some'}
                  onChange={() => selection.toggleAll(filteredIds)}
                  ariaLabel="Select all commands"
                />
              </span>
              <span>ID</span>
              <span className={cx('cmd-table-header-cell')}>
                NAME
                <span className={cx('col-resizer')} onMouseDown={nameCol.startResize} />
              </span>
              <span className={cx('cmd-table-header-cell')}>
                DESCRIPTION
                <span className={cx('col-resizer')} onMouseDown={descCol.startResize} />
              </span>
              <span>TAGS</span>
              <span aria-hidden="true" />
              <span aria-hidden="true" />
            </div>

            {filteredCommands.map((c, index) => {
              const isSelected = selection.selected.has(c.id);
              return (
                <div
                  key={c.id}
                  aria-selected={isSelected}
                  className={cx('cmd-table-row', 'with-tags', { selected: isSelected })}
                  style={columnWidthStyle}
                >
                  <span
                    className={cx('cmd-table-checkbox-cell')}
                    onClick={e => {
                      e.stopPropagation();
                      if (e.shiftKey) {
                        e.preventDefault();
                        selection.handleRowClick(filteredIds, index, true);
                      }
                    }}
                  >
                    <Checkbox
                      checked={isSelected}
                      onChange={() => selection.toggle(c.id)}
                      ariaLabel={`Select ${c.name}`}
                    />
                  </span>
                  <span className={cx('cmd-table-id')}>0x{toHexString(c.opcode, 2)}</span>
                  <span className={cx('cmd-table-name')} title={c.name}>{c.name}</span>
                  <span className={cx('cmd-table-desc')} title={c.description ?? undefined}>{c.description}</span>
                  <span className={cx('cmd-table-tags')}>
                    <TagsCell tags={c.tags} />
                  </span>
                  <span aria-hidden="true" />
                  <span className={cx('cmd-row-actions')} onClick={e => e.stopPropagation()}>
                    <button className={cx('btn-ghost-icon')} onClick={() => handleDuplicateCommand(c)} title="Duplicate command" aria-label={`Duplicate ${c.name}`}>
                      <Copy size={18} />
                    </button>
                    <button className={cx('btn-ghost-icon')} onClick={() => handleEditCommand(c)} title="Edit command" aria-label={`Edit ${c.name}`}>
                      <Edit2 size={18} />
                    </button>
                    <button className={cx('btn-ghost-icon', 'btn-ghost-delete')} onClick={() => setPendingDeleteId(c.id)} title="Delete command" aria-label={`Delete ${c.name}`}>
                      <Trash2 size={18} />
                    </button>
                  </span>
                </div>
              );
            })}
            {filteredCommands.length === 0 && <div className={cx('list-empty')}>No commands found.</div>}
          </div>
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

      <ConfirmDialog
        open={bulkDeleteOpen}
        title={`Delete ${selectedCommands.length} command${selectedCommands.length > 1 ? 's' : ''}?`}
        message={bulkDeleteMessage}
        confirmLabel="Delete"
        danger
        onConfirm={handleBulkDelete}
        onCancel={() => setBulkDeleteOpen(false)}
      />
    </div>
  );
};
