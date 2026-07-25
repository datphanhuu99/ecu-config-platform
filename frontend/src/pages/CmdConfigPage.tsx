import React, { useState } from 'react';
import { SendingCommandConfig } from '../components/configure/SendingCommandConfig';
import { ReceivingCommandConfig } from '../components/configure/ReceivingCommandConfig';
import classNames from 'classnames/bind';
import styles from '../assets/styles/CmdConfigPage.module.scss';

const cx = classNames.bind(styles);

type InnerTab = 'sending' | 'receiving';

export const CmdConfigPage: React.FC = () => {
  const [innerTab, setInnerTab] = useState<InnerTab>('sending');

  return (
    <div className={cx('cmd-config-page')}>
      <nav className={cx('inner-tabs-navigation')}>
        <button 
          className={cx('inner-tab-btn', { active: innerTab === 'sending' })} 
          onClick={() => setInnerTab('sending')}
        >
          Sending Command
        </button>
        <button 
          className={cx('inner-tab-btn', { active: innerTab === 'receiving' })} 
          onClick={() => setInnerTab('receiving')}
        >
          Receiving Command
        </button>
      </nav>

      {/* Render sub-components based on state */}
      {innerTab === 'sending' && <SendingCommandConfig />}
      {innerTab === 'receiving' && <ReceivingCommandConfig />}
    </div>
  );
};
