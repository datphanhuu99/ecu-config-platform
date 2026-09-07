import { httpClient } from './httpClient';
import { RxCommand, RxCommandWithPayloads, RxCommandCreatePayload } from '../types';

const API_BASE_V1 = '/api/v1';

export const rxCommandApi = {
  getCommands: (offset = 0, limit = 100) => {
    return httpClient.get<RxCommand[]>(`${API_BASE_V1}/rx-commands`, { params: { offset, limit } });
  },

  getCommand: (id: number) => {
    return httpClient.get<RxCommandWithPayloads>(`${API_BASE_V1}/rx-commands/${id}`);
  },

  createCommand: (payload: RxCommandCreatePayload) => {
    return httpClient.post<RxCommandWithPayloads>(`${API_BASE_V1}/rx-commands`, payload);
  },

  updateCommand: (id: number, payload: RxCommandCreatePayload) => {
    return httpClient.put<RxCommandWithPayloads>(`${API_BASE_V1}/rx-commands/${id}`, payload);
  },

  deleteCommand: (id: number) => {
    return httpClient.delete(`${API_BASE_V1}/rx-commands/${id}`);
  }
};
