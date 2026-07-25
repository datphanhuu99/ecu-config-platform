import { httpClient } from './httpClient';
import { CustomCommand, CreateCommandPayload } from '../types';

const API_BASE_V1 = '/api/v1';

export const commandApi = {
  getCommands: () => {
    return httpClient.get<CustomCommand[]>(`${API_BASE_V1}/commands`);
  },

  createCommand: (payload: CreateCommandPayload) => {
    return httpClient.post<CustomCommand>(`${API_BASE_V1}/commands`, payload);
  },

  updateCommand: (id: number, payload: CreateCommandPayload) => {
    return httpClient.put<CustomCommand>(`${API_BASE_V1}/commands/${id}`, payload);
  },

  deleteCommand: (id: number) => {
    return httpClient.delete(`${API_BASE_V1}/commands/${id}`);
  }
};
