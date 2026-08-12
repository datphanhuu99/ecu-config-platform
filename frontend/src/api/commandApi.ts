import { httpClient } from './httpClient';
import { TxCommand, TxCommandWithPayloads, TxCommandCreatePayload } from '../types';

const API_BASE_V1 = '/api/v1';

export const commandApi = {
  getCommands: (offset = 0, limit = 100) => {
    return httpClient.get<TxCommand[]>(`${API_BASE_V1}/tx-commands`, { params: { offset, limit } });
  },

  getCommand: (id: number) => {
    return httpClient.get<TxCommandWithPayloads>(`${API_BASE_V1}/tx-commands/${id}`);
  },

  createCommand: (payload: TxCommandCreatePayload) => {
    return httpClient.post<TxCommandWithPayloads>(`${API_BASE_V1}/tx-commands`, payload);
  },

  updateCommand: (id: number, payload: TxCommandCreatePayload) => {
    return httpClient.put<TxCommandWithPayloads>(`${API_BASE_V1}/tx-commands/${id}`, payload);
  },

  deleteCommand: (id: number) => {
    return httpClient.delete(`${API_BASE_V1}/tx-commands/${id}`);
  }
};
