import { useState, useCallback } from 'react';
import { commandApi } from '../api/commandApi';
import { CustomCommand } from '../types';

export const useCommands = () => {
  const [commands, setCommands] = useState<CustomCommand[]>([]);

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
