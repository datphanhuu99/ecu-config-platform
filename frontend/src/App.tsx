import React, { useEffect, useState } from 'react';
import { DashboardPage } from './pages/DashboardPage';
import { TxCommandPage } from './pages/TxCommandPage';
import { RxCommandPage } from './pages/RxCommandPage';
import { SendingPage } from './pages/SendingPage';
import { ParametersPage } from './pages/ParametersPage';
import { ImportExportPage } from './pages/ImportExportPage';
import { useTheme } from './hooks/useTheme';
import { useEcuConnectionContext } from './contexts/EcuConnectionContext';
import { Activity, Cpu, Send, Sun, Moon, MonitorUp, MonitorDown, SlidersHorizontal, Menu, ArrowLeftRight } from 'lucide-react';
import classNames from 'classnames/bind';
import styles from './assets/styles/App.module.scss';

const cx = classNames.bind(styles);

type PageType = 'dashboard' | 'tx-command' | 'rx-command' | 'sending' | 'import-export' | 'parameters';

const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<PageType>('dashboard');
  /* Trên PC: sidebar đẩy ra/thu vào, main-content co giãn theo.
     Dưới $lg: drawer trượt ra đè lên nội dung. Cùng một state, hai kiểu
     hiển thị do CSS quyết định. */
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { theme, toggleTheme } = useTheme();
  const { status } = useEcuConnectionContext();

  /* Drawer trên mobile phủ lên nội dung nên chọn xong phải thu lại ngay thì
     mới thấy trang vừa chuyển tới. Trên PC sidebar chỉ đẩy layout chứ không
     che gì, giữ nguyên trạng thái người dùng đã chọn.
     Ngưỡng phải khớp $lg trong _breakpoints.scss. */
  const goTo = (tab: PageType) => {
    setActiveTab(tab);
    if (window.matchMedia('(max-width: 1023px)').matches) {
      setSidebarOpen(false);
    }
  };

  /* Drawer phủ kín nội dung, để trang nền cuộn được phía sau sẽ rất khó chịu
     — khoá cuộn body trong lúc mở. Dùng class chứ không set style trực tiếp
     để không ghi đè `overflow` mà global.scss đang quản. */
  useEffect(() => {
    document.body.classList.toggle('nav-open', sidebarOpen);
    return () => document.body.classList.remove('nav-open');
  }, [sidebarOpen]);

  useEffect(() => {
    if (!sidebarOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setSidebarOpen(false);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [sidebarOpen]);

  return (
    <div className={cx('app-shell')}>
      {/* HEADER */}
      <header className={cx('header')}>
        {/* Nút thu/mở sidebar, đặt sát trái header — thẳng cột với sidebar
            bên dưới. Trên PC nó đẩy/thu sidebar, dưới $lg nó mở drawer. */}
        <button
          className={cx('nav-trigger')}
          onClick={() => setSidebarOpen(open => !open)}
          aria-label={sidebarOpen ? 'Collapse navigation' : 'Expand navigation'}
          aria-expanded={sidebarOpen}
        >
          <Menu size={20} />
        </button>

        <div className={cx('header-brand')}>
          <Cpu size={22} />
          <span className={cx('header-brand-title')}>ECU Configurator</span>
        </div>
        <div className={cx('header-actions')}>
          <div
            className={cx('status-pill', 'header-status', status?.connected ? 'status-connected' : 'status-disconnected')}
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
        {/* LEFT SIDEBAR — .sidebar-rail giữ chỗ cố định trong flex row, còn
            .sidebar nổi lên trên nó khi mở rộng, nên nội dung không bị đẩy. */}
        {sidebarOpen && (
          <div
            className={cx('sidebar-backdrop')}
            onClick={() => setSidebarOpen(false)}
            aria-hidden="true"
          />
        )}

        <aside className={cx('sidebar-rail', { open: sidebarOpen })}>
          <div className={cx('sidebar', { open: sidebarOpen })}>
            <nav className={cx('sidebar-nav')}>
              <button
                className={cx('sidebar-btn', { active: activeTab === 'dashboard' })}
                onClick={() => goTo('dashboard')}
              >
                <Activity size={18} /> <span className={cx('sidebar-btn-label')}>Dashboard</span>
              </button>

              <button
                className={cx('sidebar-btn', { active: activeTab === 'tx-command' })}
                onClick={() => goTo('tx-command')}
              >
                <MonitorUp size={18} /> <span className={cx('sidebar-btn-label')}>TX Command</span>
              </button>

              <button
                className={cx('sidebar-btn', { active: activeTab === 'rx-command' })}
                onClick={() => goTo('rx-command')}
              >
                <MonitorDown size={18} /> <span className={cx('sidebar-btn-label')}>RX Command</span>
              </button>

              <button
                className={cx('sidebar-btn', { active: activeTab === 'sending' })}
                onClick={() => goTo('sending')}
              >
                <Send size={18} /> <span className={cx('sidebar-btn-label')}>Sending</span>
              </button>

              <button
                className={cx('sidebar-btn', { active: activeTab === 'import-export' })}
                onClick={() => goTo('import-export')}
              >
                <ArrowLeftRight size={18} /> <span className={cx('sidebar-btn-label')}>Import / Export</span>
              </button>

              <button
                className={cx('sidebar-btn', { active: activeTab === 'parameters' })}
                onClick={() => goTo('parameters')}
              >
                <SlidersHorizontal size={18} /> <span className={cx('sidebar-btn-label')}>Parameters</span>
              </button>
            </nav>
          </div>
        </aside>

        {/* MAIN CONTENT */}
        <main className={cx('main-content')}>
          {activeTab === 'dashboard' && <DashboardPage />}
          {activeTab === 'tx-command' && <TxCommandPage />}
          {activeTab === 'rx-command' && <RxCommandPage />}
          {activeTab === 'sending' && <SendingPage />}
          {activeTab === 'import-export' && <ImportExportPage />}
          {activeTab === 'parameters' && <ParametersPage />}
        </main>
      </div>
    </div>
  );
};

export default App;
