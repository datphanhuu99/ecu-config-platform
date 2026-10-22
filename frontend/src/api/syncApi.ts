import { httpClient } from './httpClient';
import { ImportResponse } from '../types';

const API_BASE_V1 = '/api/v1';

/* The backend treats an empty id list as "export everything", so there is no
   way to say "none of this kind". Sending a UUID that can never match makes
   the filter return nothing for that side. */
const MATCH_NOTHING_ID = '00000000-0000-0000-0000-000000000000';

export const syncApi = {
  exportCommands: (txIds: string[], rxIds: string[]) => {
    return httpClient.get<Blob>(`${API_BASE_V1}/sync/export`, {
      params: {
        tx_ids: txIds.length ? txIds : [MATCH_NOTHING_ID],
        rx_ids: rxIds.length ? rxIds : [MATCH_NOTHING_ID],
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
