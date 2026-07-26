import { httpClient } from './httpClient';
import { EcuStatusData, CommunicationLog, MockSettingsPayload } from '../types';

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
    return httpClient.get<CommunicationLog[]>(`${API_BASE_V1}/ecu/logs`);
  },

  updateMockSettings: (settings: MockSettingsPayload) => {
    return httpClient.post(`${API_BASE_V1}/ecu/mock-settings`, settings);
  },

  sendCustomCommand: (commandId: number, payload: Record<string, string>) => {
    return httpClient.post(`${API_BASE_V1}/commands/${commandId}/send`, { payload })
  } 
};
