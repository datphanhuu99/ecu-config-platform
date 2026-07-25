import React, { useState } from 'react';
import { DashboardPage } from './pages/DashboardPage';
import { CmdConfigPage } from './pages/CmdConfigPage';
import { SendingPage } from './pages/SendingPage';
import { Activity, Settings, Cpu, Send } from 'lucide-react';
import classNames from 'classnames/bind';
import styles from './assets/styles/App.module.scss';

const cx = classNames.bind(styles);

const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'dashboard' | 'configure' | 'sending'>('dashboard');

  return (
    <div className={cx('app-layout')}>
      {/* LEFT SIDEBAR */}
      <aside className={cx('sidebar')}>
        <div className={cx('logo-section')}>
          <h1><Cpu size={28} color="#818cf8" /> ECU Config</h1>
          <p>Advanced serial tools</p>
        </div>

        <nav className={cx('sidebar-nav')}>
          <button 
            className={cx('sidebar-btn', { active: activeTab === 'dashboard' })} 
            onClick={() => setActiveTab('dashboard')}
          >
            <Activity size={18} /> Dashboard
          </button>
          <button 
            className={cx('sidebar-btn', { active: activeTab === 'sending' })} 
            onClick={() => setActiveTab('sending')}
          >
            <Send size={18} /> Sending
          </button>
          <button 
            className={cx('sidebar-btn', { active: activeTab === 'configure' })} 
            onClick={() => setActiveTab('configure')}
          >
            <Settings size={18} /> CMD Config
          </button>
        </nav>
      </aside>
      
      {/* MAIN CONTENT AREA */}
      <main className={cx('main-content')}>
        {activeTab === 'dashboard' && <DashboardPage />}
        {activeTab === 'configure' && <CmdConfigPage />}
        {activeTab === 'sending' && <SendingPage />}
      </main>
    </div>
  );
};

export default App;
