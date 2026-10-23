import { httpClient } from './httpClient';
import { ImportResponse } from '../types';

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

  /**
   * A command id already in the DB gets replaced in place rather than blocking the import.
   * The response lists every command written, so the caller can turn it into a log file.
   */
  importCommands: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return httpClient.post<ImportResponse>(`${API_BASE_V1}/sync/import`, formData);
  },
};
