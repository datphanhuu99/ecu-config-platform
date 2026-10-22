import React, { useState } from 'react';
import { Plus, Trash2, ChevronDown, GripVertical } from 'lucide-react';
import { RxPayloadType } from '../../types';
import { RxPayloadOptionRow, RxOptionForm } from './RxPayloadOptionRow';
import { CustomSelect } from '../common/CustomSelect';
import { NumberStepper } from '../common/NumberStepper';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/CmdConfigPage.module.scss';

const cx = classNames.bind(styles);

export type RxFieldForm = {
  id?: string;
  name: string;
  description: string;
  type: RxPayloadType;
  size: string;
  options: RxOptionForm[];
};

interface RxPayloadFieldCardProps {
  field: RxFieldForm;
  index: number;
  onChange: (patch: Partial<RxFieldForm>) => void;
  onRemove: () => void;
  onDragStart?: (index: number) => void;
  onDrop?: (targetIndex: number) => void;
  isDragging?: boolean;
  isDragOver?: boolean;
  onDragEnter?: (index: number) => void;
  onDragLeave?: () => void;
}

export const RxPayloadFieldCard: React.FC<RxPayloadFieldCardProps> = ({ field, index, onChange, onRemove, onDragStart, onDrop, isDragging, isDragOver, onDragEnter, onDragLeave }) => {
  const [collapsed, setCollapsed] = useState(false);

  const handleTypeChange = (newType: RxPayloadType) => {
    if (newType === 'SELECT' && field.options.length === 0) {
      onChange({ type: newType, options: [{ name: '', size: '1', bitMode: false, bits: [] }] });
    } else {
      onChange({ type: newType });
    }
  };

  const handleAddOption = () => {
    onChange({ options: [...field.options, { name: '', size: '1', bitMode: false, bits: [] }] });
  };

  const handleRemoveOption = (optIndex: number) => {
    const options = [...field.options];
    options.splice(optIndex, 1);
    onChange({ options });
  };

  const handleOptionChange = (optIndex: number, patch: Partial<RxOptionForm>) => {
    const options = [...field.options];
    options[optIndex] = { ...options[optIndex], ...patch };
    onChange({ options });
  };

  return (
    <div
      className={cx('field-block', { dragging: isDragging, 'drag-over': isDragOver })}
      onDragOver={e => {
        e.preventDefault();
        onDragEnter?.(index);
      }}
      onDragLeave={() => onDragLeave?.()}
      onDrop={() => onDrop?.(index)}
    >
      <div className={cx('field-block-header', { collapsed })} onClick={() => setCollapsed(c => !c)}>
        <span
          className={cx('field-drag-handle')}
          draggable
          onDragStart={e => { e.stopPropagation(); onDragStart?.(index); }}
          onClick={e => e.stopPropagation()}
          title="Drag to reorder"
        >
          <GripVertical size={16} />
        </span>
        <span className={cx('field-index-badge')}>{index + 1}</span>
        <span className={cx('field-block-title')}>{field.name || 'Untitled field'}</span>
        <ChevronDown size={18} className={cx('field-collapse-chevron', { collapsed })} />
        <button
          className={cx('btn', 'btn-secondary', 'btn-delete')}
          onClick={e => { e.stopPropagation(); onRemove(); }}
          title="Remove field"
        >
          <Trash2 size={16} />
        </button>
      </div>

      <div className={cx('field-block-body', { collapsed })}>
        <div className={cx('form-row')}>
          <div className={cx('form-group', 'form-col')}>
            <label>Name</label>
            <input type="text" className={cx('form-control')} placeholder="Status" value={field.name} onChange={e => onChange({ name: e.target.value })} />
          </div>
          {/* SELECT lấy kích thước từ từng option nên không có ô Size ở đây;
              chỉ INPUT mới cần, và nó đứng ngang hàng với Name. */}
          {field.type === 'INPUT' && (
            <div className={cx('form-group', 'form-col', 'form-col-size')}>
              <label>Size (bytes)</label>
              <NumberStepper value={field.size} onChange={v => onChange({ size: v })} min={1} />
            </div>
          )}
          <div className={cx('form-group', 'form-col', 'form-col-type')}>
            <label>Type</label>
            <CustomSelect
              value={field.type}
              onChange={v => handleTypeChange(v as RxPayloadType)}
              options={[{ label: 'INPUT', value: 'INPUT' }, { label: 'SELECT', value: 'SELECT' }]}
            />
          </div>
        </div>

        <div className={cx('form-group')}>
          <label>Description (optional)</label>
          <input type="text" className={cx('form-control')} placeholder="What this field carries" value={field.description} onChange={e => onChange({ description: e.target.value })} />
        </div>

        {field.type === 'SELECT' && (
          <div className={cx('form-group')}>
            <label>Options</label>
            <div className={cx('option-list')}>
              {field.options.map((o, oi) => (
                <RxPayloadOptionRow
                  key={oi}
                  option={o}
                  onChange={patch => handleOptionChange(oi, patch)}
                  onRemove={() => handleRemoveOption(oi)}
                />
              ))}
              <button className={cx('btn', 'btn-dashed', 'btn-add-option')} onClick={handleAddOption}>
                <Plus size={14} /> Add Option
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
