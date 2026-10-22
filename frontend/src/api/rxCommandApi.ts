import { httpClient } from './httpClient';
import { RxCommand, RxCommandWithPayloads, RxCommandCreatePayload } from '../types';

const API_BASE_V1 = '/api/v1';

export const rxCommandApi = {
  getCommands: (offset = 0, limit = 100) => {
    return httpClient.get<RxCommand[]>(`${API_BASE_V1}/rx-commands`, { params: { offset, limit } });
  },

  getCommand: (id: string) => {
    return httpClient.get<RxCommandWithPayloads>(`${API_BASE_V1}/rx-commands/${id}`);
  },

  createCommand: (payload: RxCommandCreatePayload) => {
    return httpClient.post<RxCommandWithPayloads>(`${API_BASE_V1}/rx-commands`, payload);
  },

  updateCommand: (id: string, payload: RxCommandCreatePayload) => {
    return httpClient.put<RxCommandWithPayloads>(`${API_BASE_V1}/rx-commands/${id}`, payload);
  },

  deleteCommand: (id: string) => {
    return httpClient.delete(`${API_BASE_V1}/rx-commands/${id}`);
  },

  /** All-or-nothing: one unknown id makes the backend answer 404 and delete nothing. */
  deleteCommands: (ids: string[]) => {
    return httpClient.post(`${API_BASE_V1}/rx-commands/bulk-delete`, { ids });
  }
};
