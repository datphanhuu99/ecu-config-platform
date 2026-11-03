import { httpClient } from './httpClient';
import { ImportPreviewResponse, ImportResponse } from '../types';

const API_BASE_V1 = '/api/v1';

export const syncApi = {
  exportCommands: (txIds: string[], rxIds: string[]) => {
    return httpClient.get<Blob>(`${API_BASE_V1}/sync/export`, {
      params: {
        tx_ids: txIds,
        rx_ids: rxIds,
      },
      // FastAPI reads list[UUID] from repeated keys (tx_ids=a&tx_ids=b), not tx_ids[]=a.
      paramsSerializer: { indexes: null },
      responseType: 'blob',
    });
  },

  /** Dry-run a package: reports new vs. conflicting ids, writes nothing. */
  checkImport: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return httpClient.post<ImportPreviewResponse>(`${API_BASE_V1}/sync/import/check`, formData);
  },

  /**
   * A command id already in the DB gets replaced in place unless its id is in
   * `skipIds` (a conflict the user declined to overwrite in the pre-import check).
   * The response lists every command written, so the caller can turn it into a log file.
   */
  importCommands: (file: File, skipIds: string[] = []) => {
    const formData = new FormData();
    formData.append('file', file);
    skipIds.forEach(id => formData.append('skip_ids', id));
    return httpClient.post<ImportResponse>(`${API_BASE_V1}/sync/import`, formData);
  },
};
