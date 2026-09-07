import { useState, useCallback } from 'react';
import { rxCommandApi } from '../api/rxCommandApi';
import { RxCommand } from '../types';

export const useRxCommands = () => {
  const [commands, setCommands] = useState<RxCommand[]>([]);

  const fetchCommands = useCallback(async () => {
    try {
      const res = await rxCommandApi.getCommands();
      setCommands(res.data);
    } catch (err) {
      console.error(err);
    }
  }, []);

  return { commands, fetchCommands };
};
