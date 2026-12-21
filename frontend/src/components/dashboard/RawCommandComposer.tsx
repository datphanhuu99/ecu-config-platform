import React, { useState } from 'react';
import { Send } from 'lucide-react';
import { ecuApi } from '../../api/ecuApi';
import { useEcuConnectionContext } from '../../contexts/EcuConnectionContext';
import { parseRawCommandHex } from '../../utils/hexUtils';
import { getErrorMessage } from '../../utils/errorUtils';
import classNames from 'classnames/bind';
import styles from '../../assets/styles/DashboardPage.module.scss';

const cx = classNames.bind(styles);

/**
 * Chat-style input under the console: type a full wire frame, press Enter.
 * The frame shows up in the log above through the normal TX feed, so there is
 * no separate success echo here.
 *
 * Input that parses as hex is sent as a COBS frame like before; anything else
 * is sent free-style with a CRLF (\r\n) terminator and no COBS/CRC added.
 */
export const RawCommandComposer: React.FC = () => {
  const { status } = useEcuConnectionContext();
  const [input, setInput] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [isSending, setIsSending] = useState(false);

  const isConnected = Boolean(status?.connected);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;

    const parsed = parseRawCommandHex(input);

    setIsSending(true);
    try {
      if (parsed.ok) {
        await ecuApi.sendRawCommand(parsed.hex);
      } else {
        await ecuApi.sendFreeText(input);
      }
      setInput('');
      setError(null);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to send frame.'));
    } finally {
      setIsSending(false);
    }
  };

  return (
    <form className={cx('composer')} onSubmit={handleSubmit}>
      <div className={cx('composer-row')}>
        <input
          className={cx('form-control', 'composer-input', { invalid: error })}
          value={input}
          onChange={e => { setInput(e.target.value); setError(null); }}
          placeholder={isConnected ? 'Frame… e.g. 07 10 02 01 2C 27 D8 00' : 'ECU not connected'}
          disabled={!isConnected}
          spellCheck={false}
          autoComplete="off"
          aria-label="Raw frame bytes"
        />
        <button
          type="submit"
          className={cx('composer-send')}
          disabled={!isConnected || isSending || !input.trim()}
          title="Send"
          aria-label="Send frame"
        >
          <Send size={16} />
        </button>
      </div>
      <p className={cx('composer-hint', { error })}>
        {error ?? 'Enter a full COBS frame (CMD + DATA + CRC16, trailing 00 optional), or free-style text (sent with \\r\\n).'}
      </p>
    </form>
  );
};
