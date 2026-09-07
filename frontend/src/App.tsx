import React, { useState } from 'react';
import { DashboardPage } from './pages/DashboardPage';
import { SendingCommandConfig } from './components/configure/SendingCommandConfig';
import { ReceivingCommandConfig } from './components/configure/ReceivingCommandConfig';
import { SendingPage } from './pages/SendingPage';
import { ParametersPage } from './pages/ParametersPage';
import { useTheme } from './hooks/useTheme';
import { useEcuConnectionContext } from './contexts/EcuConnectionContext';
import { Activity, Cpu, Send, Sun, Moon, ArrowUp, ArrowDown, SlidersHorizontal } from 'lucide-react';
import classNames from 'classnames/bind';
import styles from './assets/styles/App.module.scss';

const cx = classNames.bind(styles);

type PageType = 'dashboard' | 'tx-command' | 'rx-command' | 'sending' | 'parameters';

const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<PageType>('dashboard');
  const { theme, toggleTheme } = useTheme();
  const { status } = useEcuConnectionContext();

  return (
    <div className={cx('app-shell')}>
      {/* HEADER */}
      <header className={cx('header')}>
        <div className={cx('header-brand')}>
          <Cpu size={24} />
          <div className={cx('header-brand-text')}>
            <div className={cx('header-brand-title')}>ECU Config</div>
            <div className={cx('header-brand-subtitle')}>Advanced serial tools</div>
          </div>
        </div>
        <div className={cx('header-actions')}>
          <div
            className={cx('status-pill', status?.connected ? 'status-connected' : 'status-disconnected')}
            title={status?.connected ? 'ECU link is open' : 'No ECU connected — open Parameters to connect'}
          >
            <div className={cx('pulse-dot')}></div>
            {status?.connected
              ? `${status.port} · ${status.baudrate} bps`
              : 'DISCONNECTED'}
          </div>
          <div className={cx('header-user')}>
            <div className={cx('header-user-name')}>User Name</div>
            <div className={cx('header-user-email')}>user@example.com</div>
          </div>
          <div className={cx('header-avatar')}>UN</div>
          <button
            className={cx('theme-toggle')}
            onClick={toggleTheme}
            title={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
          >
            {theme === 'dark' ? <Sun size={20} /> : <Moon size={20} />}
          </button>
        </div>
      </header>

      {/* MAIN LAYOUT */}
      <div className={cx('app-layout')}>
        {/* LEFT SIDEBAR */}
        <aside className={cx('sidebar')}>
          <nav className={cx('sidebar-nav')}>
          <button
            className={cx('sidebar-btn', { active: activeTab === 'dashboard' })}
            onClick={() => setActiveTab('dashboard')}
          >
            <Activity size={18} /> Dashboard
          </button>

          <button
            className={cx('sidebar-btn', { active: activeTab === 'tx-command' })}
            onClick={() => setActiveTab('tx-command')}
          >
            <ArrowUp size={18} /> TX Command
          </button>

          <button
            className={cx('sidebar-btn', { active: activeTab === 'rx-command' })}
            onClick={() => setActiveTab('rx-command')}
          >
            <ArrowDown size={18} /> RX Command
          </button>

          <button
            className={cx('sidebar-btn', { active: activeTab === 'sending' })}
            onClick={() => setActiveTab('sending')}
          >
            <Send size={18} /> Sending
          </button>

          <button
            className={cx('sidebar-btn', { active: activeTab === 'parameters' })}
            onClick={() => setActiveTab('parameters')}
          >
            <SlidersHorizontal size={18} /> Parameters
          </button>
        </nav>
      </aside>

      {/* MAIN CONTENT */}
      <main className={cx('main-content')}>
        {activeTab === 'dashboard' && <DashboardPage />}
        {activeTab === 'tx-command' && <SendingCommandConfig />}
        {activeTab === 'rx-command' && <ReceivingCommandConfig />}
        {activeTab === 'sending' && <SendingPage />}
        {activeTab === 'parameters' && <ParametersPage />}
      </main>
    </div>
    </div>
  );
};

export default App;
