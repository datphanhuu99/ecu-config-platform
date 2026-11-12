import React from 'react';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/CmdConfigPage.module.scss';

const cx = classNames.bind(styles);

// Tags column is a fixed width (see CmdConfigPage.module.scss); only show as
// many chips as reliably fit in it, and fold the rest behind a "+N" chip
// whose hover popover lists them, rather than letting extra chips clip mid-word.
const MAX_VISIBLE_TAGS = 2;

interface Props {
  tags?: string | null;
}

/** Tags cell for the TX/RX command tables: shared so both stay in sync. */
export const TagsCell: React.FC<Props> = ({ tags }) => {
  const tagList = tags ? tags.split(',').filter(Boolean) : [];
  if (tagList.length === 0) {
    return <span className={cx('cmd-table-tags-empty')}>—</span>;
  }

  const visible = tagList.slice(0, MAX_VISIBLE_TAGS);
  const hidden = tagList.slice(MAX_VISIBLE_TAGS);

  return (
    <>
      {visible.map(tag => (
        <span key={tag} className={cx('cmd-table-tag-chip')} title={tag}>{tag}</span>
      ))}
      {hidden.length > 0 && (
        <span className={cx('cmd-table-tag-more-wrap')} tabIndex={0}>
          <span className={cx('cmd-table-tag-chip', 'cmd-table-tag-more')}>+{hidden.length}</span>
          <span className={cx('cmd-table-tag-tooltip')} role="tooltip">
            {hidden.map(tag => (
              <span key={tag} className={cx('cmd-table-tag-chip')}>{tag}</span>
            ))}
          </span>
        </span>
      )}
    </>
  );
};
