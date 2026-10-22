import { useCallback, useEffect, useState } from 'react';

/**
 * A set of selected ids that forgets ids no longer in `availableIds`,
 * so a refetch after delete never leaves ghosts in the selection.
 */
export const useSelection = (availableIds: string[]) => {
  const [selected, setSelected] = useState<Set<string>>(() => new Set());
  const availableKey = availableIds.join(',');

  // Keyed on the joined string: availableIds is a new array every render.
  useEffect(() => {
    const available = new Set(availableKey ? availableKey.split(',') : []);
    setSelected(prev => {
      const next = new Set([...prev].filter(id => available.has(id)));
      return next.size === prev.size ? prev : next;
    });
  }, [availableKey]);

  const toggle = useCallback((id: string) => {
    setSelected(prev => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }, []);

  /** Select every id in `ids`, or unselect them all if they already are. */
  const toggleAll = useCallback((ids: string[]) => {
    setSelected(prev => {
      const allSelected = ids.length > 0 && ids.every(id => prev.has(id));
      const next = new Set(prev);
      ids.forEach(id => (allSelected ? next.delete(id) : next.add(id)));
      return next;
    });
  }, []);

  const clear = useCallback(() => setSelected(new Set()), []);

  return { selected, toggle, toggleAll, clear };
};
