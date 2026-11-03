import { useState, useCallback } from 'react';
import { tagsApi } from '../api/tagsApi';

/** Shared TX+RX tag pool, for the tag input's autocomplete suggestions. */
export const useTags = () => {
  const [tags, setTags] = useState<string[]>([]);

  const fetchTags = useCallback(async () => {
    try {
      const res = await tagsApi.getTags();
      setTags(res.data);
    } catch (err) {
      console.error(err);
    }
  }, []);

  return { tags, fetchTags };
};
