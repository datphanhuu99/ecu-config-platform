import { useEffect, useRef, useState } from 'react';

type SelectionState = 'none' | 'some' | 'all';

/**
 * Multi-select over a list, keyed by id. `items`/`getId` are the full
 * backing list (used only to prune ids that disappear, e.g. after a
 * delete) — selection itself is a Set of ids, so it survives a caller
 * re-rendering with a filtered subset (search) without being cleared.
 * Range (shift-click) and "select all" always operate on whatever
 * `visibleIds` the caller passes in, which is normally the filtered list.
 */
export function useMultiSelect<T>(items: T[], getId: (item: T) => string) {
  const [selected, setSelected] = useState<Set<string>>(() => new Set());
  const lastIndexRef = useRef<number | null>(null);
  const allIdsKey = items.map(getId).join('\u0000');

  useEffect(() => {
    const available = new Set(allIdsKey ? allIdsKey.split('\u0000') : []);
    setSelected(prev => {
      const next = new Set([...prev].filter(id => available.has(id)));
      return next.size === prev.size ? prev : next;
    });
  }, [allIdsKey]);

  const toggle = (id: string) => {
    setSelected(prev => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  /** Header checkbox click: select all of `visibleIds`, or clear them if all are already selected. */
  const toggleAll = (visibleIds: string[]) => {
    setSelected(prev => {
      const allSelected = visibleIds.length > 0 && visibleIds.every(id => prev.has(id));
      const next = new Set(prev);
      visibleIds.forEach(id => (allSelected ? next.delete(id) : next.add(id)));
      return next;
    });
  };

  /** Ctrl/Cmd+A: always selects, never toggles off. */
  const selectAll = (visibleIds: string[]) => {
    setSelected(prev => {
      const next = new Set(prev);
      visibleIds.forEach(id => next.add(id));
      return next;
    });
  };

  const clear = () => {
    setSelected(new Set());
    lastIndexRef.current = null;
  };

  /** Plain click toggles the row at `index`; shift-click extends the
   * selection from the last clicked row, both scoped to `visibleIds`. */
  const handleRowClick = (visibleIds: string[], index: number, shiftKey: boolean) => {
    const id = visibleIds[index];
    if (id === undefined) return;

    if (shiftKey && lastIndexRef.current !== null) {
      const [start, end] = lastIndexRef.current < index
        ? [lastIndexRef.current, index]
        : [index, lastIndexRef.current];
      setSelected(prev => {
        const next = new Set(prev);
        for (let i = start; i <= end; i++) next.add(visibleIds[i]);
        return next;
      });
    } else {
      toggle(id);
    }
    lastIndexRef.current = index;
  };

  const selectionState = (visibleIds: string[]): SelectionState => {
    if (visibleIds.length === 0) return 'none';
    const count = visibleIds.filter(id => selected.has(id)).length;
    if (count === 0) return 'none';
    return count === visibleIds.length ? 'all' : 'some';
  };

  return { selected, toggle, toggleAll, selectAll, clear, handleRowClick, selectionState };
}
