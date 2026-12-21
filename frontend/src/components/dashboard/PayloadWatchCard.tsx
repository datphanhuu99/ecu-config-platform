import React, { useState } from 'react';
import { ChevronDown } from 'lucide-react';
import { PayloadWatchNode } from '../../utils/payloadWatch';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/DashboardPage.module.scss';

const cx = classNames.bind(styles);

interface Props {
  commandName: string;
  payloadCount: number;
  bitFieldCount: number;
  fields: PayloadWatchNode[];
}

/** Bit flags nest at most payload > option > bit, so depth never exceeds this. */
const DEPTH_CLASSES = ['depth-0', 'depth-1', 'depth-2'] as const;
const depthClass = (depth: number) => DEPTH_CLASSES[Math.min(depth, DEPTH_CLASSES.length - 1)];

const FieldNode: React.FC<{ node: PayloadWatchNode; depth: number }> = ({ node, depth }) => {
  if (node.kind === 'group') {
    // Nesting goes payload > option > bit. A top-level payload group stays
    // untagged so its label lines up flush with the plain field rows beside
    // it; only the nested option tier gets a tag, since that's the one that
    // could otherwise be mistaken for a bit row.
    const header = (
      <div className={cx('watch-field-group-label', depthClass(depth))}>
        {depth > 0 && <span className={cx('watch-field-group-kind')}>Option</span>}
        {node.label}
      </div>
    );
    const children = node.children.map(child => (
      <FieldNode key={child.label} node={child} depth={depth + 1} />
    ));

    // An option's children are always its bit fields — set those off with
    // the same dashed rule the RX config editor uses for its bit panel.
    if (depth === 1) {
      return (
        <>
          {header}
          <div className={cx('watch-bit-panel')}>{children}</div>
        </>
      );
    }

    return (
      <>
        {header}
        {children}
      </>
    );
  }

  return (
    <div className={cx('watch-field-row', depthClass(depth))}>
      <span className={cx('watch-field-label')}>{node.label}</span>
      <span className={cx('watch-value')}>
        {node.value === null ? (
          <span className={cx('watch-waiting')}>No frame received yet</span>
        ) : (
          // Keyed by the timestamp so the flash replays on every new frame.
          <span key={node.receivedAt} className={cx('watch-flash')}>{node.value}</span>
        )}
      </span>
      <span className={cx('watch-time')}>
        {node.receivedAt ? new Date(node.receivedAt).toLocaleTimeString() : '—'}
      </span>
    </div>
  );
};

/**
 * One watched RX command, shown as a field-block-style card: a single
 * payload is simple enough to show in full; a command with several
 * payloads collapses behind a summary until the user opens it, so the
 * list doesn't run command name, payload and bit fields together. Sibling
 * bit flags nest under their shared option/payload label instead of each
 * repeating the full dotted path.
 */
export const PayloadWatchCard: React.FC<Props> = ({ commandName, payloadCount, bitFieldCount, fields }) => {
  const isMulti = payloadCount > 1;
  const [collapsed, setCollapsed] = useState(isMulti);

  return (
    <div className={cx('watch-card')}>
      <div
        className={cx('watch-card-header', { clickable: isMulti })}
        onClick={isMulti ? () => setCollapsed(c => !c) : undefined}
      >
        <span className={cx('watch-card-title')}>{commandName}</span>
        {isMulti && (
          <span className={cx('watch-card-summary')}>
            {payloadCount} payloads{bitFieldCount > 0 ? ` · ${bitFieldCount} with bit fields` : ''}
          </span>
        )}
        {isMulti && <ChevronDown size={18} className={cx('watch-card-chevron', { collapsed })} />}
      </div>

      <div className={cx('watch-card-body', { collapsed: isMulti && collapsed })}>
        {fields.map(f => (
          <FieldNode key={f.label} node={f} depth={0} />
        ))}
      </div>
    </div>
  );
};
