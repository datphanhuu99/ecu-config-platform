import { useState, useCallback } from 'react';
import { commandApi } from '../api/commandApi';
import { TxCommand } from '../types';

export const useCommands = () => {
  const [commands, setCommands] = useState<TxCommand[]>([]);

  const fetchCommands = useCallback(async () => {
    try {
      const res = await commandApi.getCommands();
      setCommands(res.data);
    } catch (err) {
      console.error(err);
    }
  }, []);

  return { commands, fetchCommands };
};
