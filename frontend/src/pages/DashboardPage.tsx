import React, { useState } from 'react';
import { Terminal, Eye } from 'lucide-react';
import { useLogStreamContext } from '../contexts/LogStreamContext';
import { ConsoleLog } from '../components/dashboard/ConsoleLog';
import { PayloadWatch } from '../components/dashboard/PayloadWatch';
import classNames from 'classnames/bind';
import styles from '../assets/styles/DashboardPage.module.scss';

const cx = classNames.bind(styles);

type DashboardTab = 'console' | 'watch';

const WATCHED_IDS_KEY = 'ecu.payload-watch-ids';

const readWatchedIds = (): Set<string> => {
  try {
    const raw = localStorage.getItem(WATCHED_IDS_KEY);
    return raw ? new Set(JSON.parse(raw) as string[]) : new Set();
  } catch {
    return new Set();
  }
};

const writeWatchedIds = (ids: Set<string>): void => {
  try {
    localStorage.setItem(WATCHED_IDS_KEY, JSON.stringify([...ids]));
  } catch {
    /* storage blocked or full — selection just won't survive a reload */
  }
};

export const DashboardPage: React.FC = () => {
  const { logs, clearLogs } = useLogStreamContext();
  const [activeTab, setActiveTab] = useState<DashboardTab>('console');
  const [watchedIds, setWatchedIds] = useState<Set<string>>(() => readWatchedIds());

  const handleWatchedIdsChange = (next: Set<string>) => {
    setWatchedIds(next);
    writeWatchedIds(next);
  };

  return (
    <div className={cx('card', 'dashboard')}>
      <div className={cx('tabs')} role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === 'console'}
          className={cx('tab', { active: activeTab === 'console' })}
          onClick={() => setActiveTab('console')}
        >
          <Terminal size={16} /> Console log
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === 'watch'}
          className={cx('tab', { active: activeTab === 'watch' })}
          onClick={() => setActiveTab('watch')}
        >
          <Eye size={16} /> Payload watch
          {watchedIds.size > 0 && <span className={cx('tab-count')}>{watchedIds.size}</span>}
        </button>
      </div>

      {activeTab === 'console'
        ? <ConsoleLog logs={logs} onClear={clearLogs} />
        : <PayloadWatch logs={logs} watchedIds={watchedIds} onWatchedIdsChange={handleWatchedIdsChange} />}
    </div>
  );
};
