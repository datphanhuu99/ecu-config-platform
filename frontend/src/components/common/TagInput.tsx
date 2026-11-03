import React, { useEffect, useRef, useState } from 'react';
import { X } from 'lucide-react';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/common/TagInput.module.scss';

const cx = classNames.bind(styles);

interface TagInputProps {
  /** Comma-separated tags, e.g. "work,hard" — same format the backend stores. */
  value: string;
  onChange: (value: string) => void;
  /** Known tags across TX/RX commands, offered as click-to-add suggestions. */
  suggestions: string[];
  placeholder?: string;
}

const parseTags = (value: string): string[] =>
  value ? value.split(',').map(t => t.trim()).filter(Boolean) : [];

export const TagInput: React.FC<TagInputProps> = ({ value, onChange, suggestions, placeholder }) => {
  const [draft, setDraft] = useState('');
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  const tags = parseTags(value);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const addTag = (raw: string) => {
    const cleaned = raw.trim().toLowerCase();
    if (!cleaned || tags.includes(cleaned)) {
      setDraft('');
      return;
    }
    onChange([...tags, cleaned].join(','));
    setDraft('');
  };

  const removeTag = (tag: string) => {
    onChange(tags.filter(t => t !== tag).join(','));
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      addTag(draft);
    } else if (e.key === 'Backspace' && draft === '' && tags.length > 0) {
      removeTag(tags[tags.length - 1]);
    }
  };

  /** Commit whatever's still typed when focus leaves — otherwise clicking
   * Save right after typing a tag (no Enter/comma) silently drops it. */
  const handleBlur = () => {
    if (draft.trim()) addTag(draft);
  };

  const filteredSuggestions = suggestions.filter(
    s => !tags.includes(s) && s.includes(draft.trim().toLowerCase())
  );

  return (
    <div className={cx('tag-input')} ref={containerRef}>
      <div className={cx('tag-input-box')} onClick={() => setOpen(true)}>
        {tags.map(tag => (
          <span key={tag} className={cx('tag-chip')}>
            {tag}
            <button
              type="button"
              className={cx('tag-chip-remove')}
              onClick={() => removeTag(tag)}
              aria-label={`Remove tag ${tag}`}
            >
              <X size={12} />
            </button>
          </span>
        ))}
        <input
          type="text"
          className={cx('tag-input-field')}
          placeholder={tags.length === 0 ? placeholder : ''}
          value={draft}
          onChange={e => { setDraft(e.target.value); setOpen(true); }}
          onFocus={() => setOpen(true)}
          onKeyDown={handleKeyDown}
          onBlur={handleBlur}
        />
      </div>
      {open && filteredSuggestions.length > 0 && (
        <ul className={cx('tag-suggestions')}>
          {filteredSuggestions.map(s => (
            <li key={s}>
              <button type="button" onClick={() => addTag(s)}>{s}</button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};
