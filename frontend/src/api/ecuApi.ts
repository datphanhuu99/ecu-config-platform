import { httpClient } from './httpClient';
import { EcuStatusData, EcuLogEntry } from '../types';

const API_BASE_V1 = '/api/v1';

export const ecuApi = {
  getStatus: () => {
    return httpClient.get<{success: boolean, status: EcuStatusData}>(`${API_BASE_V1}/ecu/status`);
  },

  getPorts: () => {
    return httpClient.get<{success: boolean, ports: string[]}>(`${API_BASE_V1}/ecu/ports`);
  },

  connect: (port: string, baudrate: number) => {
    return httpClient.post(`${API_BASE_V1}/ecu/connect`, { port, baudrate });
  },

  disconnect: () => {
    return httpClient.post(`${API_BASE_V1}/ecu/disconnect`);
  },

  getLogs: () => {
    return httpClient.get<EcuLogEntry[]>(`${API_BASE_V1}/ecu/logs`);
  },

  sendCustomCommand: (id: string, payload: Record<string, string>) => {
    return httpClient.post<{ success: boolean; message: string; frame_hex: string }>(
      `${API_BASE_V1}/ecu/${id}/send`, { payload },
    );
  },
};
