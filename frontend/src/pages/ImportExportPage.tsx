import React, { useEffect, useRef, useState } from 'react';
import { Download, Upload, FileArchive, X, AlertTriangle } from 'lucide-react';
import { toast } from 'react-toastify';
import { useCommands } from '../hooks/useCommands';
import { useRxCommands } from '../hooks/useRxCommands';
import { syncApi } from '../api/syncApi';
import { getErrorMessage } from '../utils/errorUtils';
import { CommandChecklist } from '../components/sync/CommandChecklist';
import { ImportConflictList } from '../components/sync/ImportConflictList';
import { buildImportLogText, importLogFileName } from '../utils/importLog';
import { ImportPreviewResponse } from '../types';
import classNames from 'classnames/bind';
import styles from '../assets/styles/ImportExportPage.module.scss';

const cx = classNames.bind(styles);

const formatSize = (bytes: number): string =>
  bytes < 1024 ? `${bytes} B` : `${(bytes / 1024).toFixed(1)} KB`;

const downloadBlob = (blob: Blob, fileName: string): void => {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = fileName;
  link.click();
  URL.revokeObjectURL(url);
};

export const ImportExportPage: React.FC = () => {
  const { commands: txCommands, fetchCommands: fetchTx } = useCommands();
  const { commands: rxCommands, fetchCommands: fetchRx } = useRxCommands();

  const [selectedTx, setSelectedTx] = useState<Set<string>>(new Set());
  const [selectedRx, setSelectedRx] = useState<Set<string>>(new Set());
  const [isExporting, setIsExporting] = useState(false);

  const [file, setFile] = useState<File | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isImporting, setIsImporting] = useState(false);
  const [isChecking, setIsChecking] = useState(false);
  const [preview, setPreview] = useState<ImportPreviewResponse | null>(null);
  const [overwriteIds, setOverwriteIds] = useState<Set<string>>(new Set());
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    fetchTx();
    fetchRx();
  }, [fetchTx, fetchRx]);

  const selectedCount = selectedTx.size + selectedRx.size;

  const handleExport = async () => {
    if (selectedCount === 0) {
      toast.warning('Please select at least one TX or RX command to export.');
      return;
    }
    setIsExporting(true);
    try {
      const res = await syncApi.exportCommands([...selectedTx], [...selectedRx]);
      const timestamp = new Date().toISOString().slice(0, 19).replace('T', '_').replace(/:/g, '-');
      downloadBlob(res.data, `commands_export_${timestamp}.zip`);
      toast.success(`Exported ${selectedTx.size} TX · ${selectedRx.size} RX commands`);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Export failed.'));
    } finally {
      setIsExporting(false);
    }
  };

  const pickFile = async (picked: File | undefined) => {
    if (!picked) return;
    if (!picked.name.toLowerCase().endsWith('.zip')) {
      toast.error('Only .zip files are allowed.');
      return;
    }
    setFile(picked);
    setPreview(null);
    // Overwriting is destructive, so nothing is pre-accepted; the user opts in per conflict.
    setOverwriteIds(new Set());
    setIsChecking(true);
    try {
      const res = await syncApi.checkImport(picked);
      setPreview(res.data);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Could not validate the package.'));
      clearFile();
    } finally {
      setIsChecking(false);
    }
  };

  const clearFile = () => {
    setFile(null);
    setPreview(null);
    setOverwriteIds(new Set());
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    pickFile(e.dataTransfer.files[0]);
  };

  const conflicts = preview?.entries.filter(e => e.action === 'conflict') ?? [];
  const createCount = preview ? preview.entries.length - conflicts.length : 0;

  const handleImport = async () => {
    if (!file || !preview) return;
    const skipIds = conflicts.filter(c => !overwriteIds.has(c.id)).map(c => c.id);
    setIsImporting(true);
    try {
      const res = await syncApi.importCommands(file, skipIds);
      toast.success(res.data.message);
      // One log file per import, naming what got created vs. overwritten.
      downloadBlob(
        new Blob([buildImportLogText(file.name, res.data)], { type: 'text/plain' }),
        importLogFileName(res.data.imported_at),
      );
      clearFile();
      await Promise.all([fetchTx(), fetchRx()]);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Import failed.'));
    } finally {
      setIsImporting(false);
    }
  };

  return (
    <div className={cx('sync-page')}>
      <section className={cx('card')}>
        <div className={cx('card-header-row', 'spread')}>
          <h2 className={cx('card-title')}><Upload size={20} /> Import</h2>
          {file && (
            <button
              className={cx('btn', 'btn-primary')}
              onClick={handleImport}
              disabled={isImporting || isChecking || !preview}
            >
              <Upload size={16} /> {isImporting ? 'Importing…' : 'Import'}
            </button>
          )}
        </div>

        <div
          className={cx('dropzone', { dragging: isDragging })}
          onClick={() => fileInputRef.current?.click()}
          onDragOver={e => { e.preventDefault(); setIsDragging(true); }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          role="button"
          tabIndex={0}
          onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') fileInputRef.current?.click(); }}
        >
          {file && (
            <button
              type="button"
              className={cx('btn', 'btn-secondary', 'btn-icon', 'dropzone-remove')}
              onClick={e => { e.stopPropagation(); clearFile(); }}
              title="Remove file"
              disabled={isImporting}
            >
              <X size={16} />
            </button>
          )}
          <FileArchive size={28} />
          {file ? (
            <>
              <span className={cx('file-name')}>{file.name}</span>
              <span className={cx('muted-text')}>{formatSize(file.size)}</span>
            </>
          ) : (
            <span>Drop an exported <b>.zip</b> here, or click to browse</span>
          )}
          <input
            ref={fileInputRef}
            type="file"
            accept=".zip,application/zip"
            className={cx('dropzone-input')}
            onChange={e => pickFile(e.target.files?.[0])}
          />
        </div>

        {file && (
          <>
            {isChecking && <p className={cx('muted-text', 'sync-hint')}>Checking for conflicts…</p>}
            {preview && (
              <ImportConflictList
                conflicts={conflicts}
                createCount={createCount}
                overwriteIds={overwriteIds}
                onChange={setOverwriteIds}
              />
            )}
          </>
        )}

        <p className={cx('sync-warning')}>
          <AlertTriangle size={16} />
          Any command in the package whose id already exists will have its data replaced in place. This cannot be undone.
        </p>
      </section>

      <section className={cx('card')}>
        <div className={cx('card-header-row', 'spread')}>
          <h2 className={cx('card-title')}><Download size={20} /> Export</h2>
          <button
            className={cx('btn', 'btn-primary')}
            onClick={handleExport}
            disabled={selectedCount === 0 || isExporting}
          >
            <Download size={16} /> {isExporting ? 'Exporting…' : 'Export .zip'}
          </button>
        </div>

        <div className={cx('checklist-grid')}>
          <CommandChecklist title="TX Commands" items={txCommands} selected={selectedTx} onChange={setSelectedTx} />
          <CommandChecklist title="RX Commands" items={rxCommands} selected={selectedRx} onChange={setSelectedRx} />
        </div>

        <p className={cx('muted-text', 'sync-hint')}>
          Selected: {selectedTx.size} TX · {selectedRx.size} RX
        </p>
      </section>
    </div>
  );
};
