import React, { useEffect, useMemo, useRef, useState } from 'react';
import { EcuLogEntry, RxCommandWithPayloads } from '../../types';
import { useRxCommands } from '../../hooks/useRxCommands';
import { rxCommandApi } from '../../api/rxCommandApi';
import { groupedPayloadRows } from '../../utils/payloadWatch';
import { CommandChecklist } from '../sync/CommandChecklist';
import { PayloadWatchCard } from './PayloadWatchCard';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/DashboardPage.module.scss';

const cx = classNames.bind(styles);

interface Props {
  logs: EcuLogEntry[];
  /** Owned by the page and persisted to localStorage, so the picks survive
   *  switching tabs, navigating away, and reloads. */
  watchedIds: Set<string>;
  onWatchedIdsChange: (next: Set<string>) => void;
}

/** Latest decoded value of each payload of the RX commands the user picked. */
export const PayloadWatch: React.FC<Props> = ({ logs, watchedIds, onWatchedIdsChange }) => {
  const { commands, fetchCommands } = useRxCommands();
  const [details, setDetails] = useState<Map<string, RxCommandWithPayloads>>(new Map());
  const requestedIds = useRef<Set<string>>(new Set());

  useEffect(() => {
    fetchCommands();
  }, [fetchCommands]);

  useEffect(() => {
    const missing = [...watchedIds].filter(id => !requestedIds.current.has(id));
    if (missing.length === 0) return;
    missing.forEach(id => requestedIds.current.add(id));

    // Card headers need the payload schema (count, bit fields) before any
    // frame has arrived, so fetch full command details for the watch list.
    Promise.all(missing.map(id => rxCommandApi.getCommand(id).then(res => [id, res.data] as const)))
      .then(entries => {
        setDetails(prev => {
          const next = new Map(prev);
          entries.forEach(([id, cmd]) => next.set(id, cmd));
          return next;
        });
      })
      .catch(err => console.error(err));
  }, [watchedIds]);

  const watchedCommands = commands.filter(cmd => watchedIds.has(cmd.id));

  const groups = useMemo(() => {
    const withDetails = commands
      .filter(cmd => watchedIds.has(cmd.id))
      .map(cmd => details.get(cmd.id))
      .filter((d): d is RxCommandWithPayloads => d !== undefined);
    return groupedPayloadRows(logs, withDetails);
  }, [logs, watchedIds, commands, details]);

  return (
    <div className={cx('watch')}>
      <div className={cx('watch-picker')}>
        <CommandChecklist
          title="RX commands"
          items={commands}
          selected={watchedIds}
          onChange={onWatchedIdsChange}
          fillHeight
        />
      </div>

      <div className={cx('watch-cards')}>
        {groups.map(g => (
          <PayloadWatchCard
            key={g.key}
            commandName={g.commandName}
            payloadCount={g.payloadCount}
            bitFieldCount={g.bitFieldCount}
            fields={g.fields}
          />
        ))}
        {watchedCommands.length === 0 && (
          <p className={cx('watch-empty')}>Chọn một hoặc nhiều RX command để theo dõi giá trị payload.</p>
        )}
        {watchedCommands.length > 0 && groups.length < watchedCommands.length && (
          <p className={cx('watch-empty')}>Đang tải thông tin payload…</p>
        )}
      </div>
    </div>
  );
};
