import { httpClient } from './httpClient';
import { TxCommand, TxCommandWithPayloads, TxCommandCreatePayload } from '../types';

const API_BASE_V1 = '/api/v1';

export const commandApi = {
  getCommands: (offset = 0, limit = 100) => {
    return httpClient.get<TxCommand[]>(`${API_BASE_V1}/tx-commands`, { params: { offset, limit } });
  },

  getCommand: (id: string) => {
    return httpClient.get<TxCommandWithPayloads>(`${API_BASE_V1}/tx-commands/${id}`);
  },

  createCommand: (payload: TxCommandCreatePayload) => {
    return httpClient.post<TxCommandWithPayloads>(`${API_BASE_V1}/tx-commands`, payload);
  },

  updateCommand: (id: string, payload: TxCommandCreatePayload) => {
    return httpClient.put<TxCommandWithPayloads>(`${API_BASE_V1}/tx-commands/${id}`, payload);
  },

  deleteCommand: (id: string) => {
    return httpClient.delete(`${API_BASE_V1}/tx-commands/${id}`);
  },

  /** All-or-nothing: one unknown id makes the backend answer 404 and delete nothing. */
  deleteCommands: (ids: string[]) => {
    return httpClient.post(`${API_BASE_V1}/tx-commands/bulk-delete`, { ids });
  }
};
