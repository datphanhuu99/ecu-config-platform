import React, { createContext, useCallback, useContext, useState } from 'react';
import { HexDecConverterDialog } from '../components/common/HexDecConverterDialog';

export interface HexDecConverterOptions {
  /** Pre-fill the dialog with this decimal value when opened. */
  initialValue?: number;
  /** What's being converted, shown under the dialog title. */
  label?: string;
  /** When given, the dialog offers "Apply" to write the converted value back here. */
  onApply?: (decimalValue: string) => void;
}

interface HexDecConverterContextValue {
  open: (options?: HexDecConverterOptions) => void;
}

/**
 * One converter dialog for the whole app instead of one per trigger site —
 * every HexDecTriggerButton just asks this context to open it with its own
 * value and (optionally) a way to write the result back.
 */
const HexDecConverterContext = createContext<HexDecConverterContextValue | null>(null);

export const HexDecConverterProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [options, setOptions] = useState<HexDecConverterOptions | null>(null);

  const open = useCallback((opts?: HexDecConverterOptions) => {
    setOptions(opts ?? {});
  }, []);

  const close = useCallback(() => setOptions(null), []);

  return (
    <HexDecConverterContext.Provider value={{ open }}>
      {children}
      <HexDecConverterDialog
        open={options !== null}
        initialValue={options?.initialValue}
        label={options?.label}
        onApply={options?.onApply}
        onClose={close}
      />
    </HexDecConverterContext.Provider>
  );
};

export const useHexDecConverter = (): HexDecConverterContextValue => {
  const ctx = useContext(HexDecConverterContext);
  if (!ctx) {
    throw new Error('useHexDecConverter must be used inside a HexDecConverterProvider');
  }
  return ctx;
};
