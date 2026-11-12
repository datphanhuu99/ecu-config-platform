import { useCallback, useRef, useState } from 'react';

interface UseResizableColumnOptions {
  initial: number;
  min: number;
  max: number;
}

/** Drag-to-resize for a single table/grid column, clamped to [min, max]. */
export function useResizableColumn({ initial, min, max }: UseResizableColumnOptions) {
  const [width, setWidth] = useState(initial);
  const startXRef = useRef(0);
  const startWidthRef = useRef(initial);

  const onMouseMove = useCallback((e: MouseEvent) => {
    const next = startWidthRef.current + (e.clientX - startXRef.current);
    setWidth(Math.min(max, Math.max(min, next)));
  }, [min, max]);

  const onMouseUp = useCallback(() => {
    document.removeEventListener('mousemove', onMouseMove);
    document.removeEventListener('mouseup', onMouseUp);
    document.body.style.removeProperty('user-select');
  }, [onMouseMove]);

  const startResize = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    startXRef.current = e.clientX;
    startWidthRef.current = width;
    document.body.style.userSelect = 'none';
    document.addEventListener('mousemove', onMouseMove);
    document.addEventListener('mouseup', onMouseUp);
  }, [width, onMouseMove, onMouseUp]);

  return { width, startResize };
}
