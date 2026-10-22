import React, { useEffect, useMemo } from 'react';
import { EcuLogEntry } from '../../types';
import { useRxCommands } from '../../hooks/useRxCommands';
import { latestPayloadRows } from '../../utils/payloadWatch';
import { CommandChecklist } from '../sync/CommandChecklist';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/DashboardPage.module.scss';

const cx = classNames.bind(styles);

interface Props {
  logs: EcuLogEntry[];
  /** Owned by the page so the picks survive switching between dashboard tabs. */
  watchedIds: Set<string>;
  onWatchedIdsChange: (next: Set<string>) => void;
}

/** Latest decoded value of each payload of the RX commands the user picked. */
export const PayloadWatch: React.FC<Props> = ({ logs, watchedIds, onWatchedIdsChange }) => {
  const { commands, fetchCommands } = useRxCommands();

  useEffect(() => {
    fetchCommands();
  }, [fetchCommands]);

  const rows = useMemo(
    () => latestPayloadRows(logs, commands.filter(cmd => watchedIds.has(cmd.id))),
    [logs, commands, watchedIds],
  );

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

      <div className={cx('watch-table-wrap')}>
        <table className={cx('watch-table')}>
          <thead>
            <tr>
              <th>Command</th>
              <th>Payload</th>
              <th>Value</th>
              <th>Updated</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(row => (
              <tr key={row.key}>
                <td className={cx('watch-command')}>{row.commandName}</td>
                <td>{row.payload}</td>
                <td className={cx('watch-value')}>
                  {row.value === null ? (
                    <span className={cx('watch-waiting')}>Chưa nhận frame</span>
                  ) : (
                    // Keyed by the timestamp so the flash replays on every new frame.
                    <span key={row.receivedAt} className={cx('watch-flash')}>{row.value}</span>
                  )}
                </td>
                <td className={cx('watch-time')}>
                  {row.receivedAt ? new Date(row.receivedAt).toLocaleTimeString() : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length === 0 && (
          <p className={cx('watch-empty')}>Chọn một hoặc nhiều RX command để theo dõi giá trị payload.</p>
        )}
      </div>
    </div>
  );
};
