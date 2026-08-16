import { httpClient } from './httpClient';
import { EcuStatusData, CommunicationLog } from '../types';

const API_BASE_V1 = '/api/v1';

export const ecuApi = {
  getStatus: () => {
    return httpClient.get<{success: boolean, status: EcuStatusData}>(`${API_BASE_V1}/ecu/status`);
  },

  connect: (port: string, baudrate: number) => {
    return httpClient.post(`${API_BASE_V1}/ecu/connect`, { port, baudrate });
  },

  disconnect: () => {
    return httpClient.post(`${API_BASE_V1}/ecu/disconnect`);
  },

  // NOT IMPLEMENTED on the backend yet — there is no /ecu/logs route and no
  // CommunicationLog table behind it. Left here as the intended contract; wire it
  // back into DashboardPage once the backend actually serves it.
  getLogs: () => {
    return httpClient.get<CommunicationLog[]>(`${API_BASE_V1}/ecu/logs`);
  },
};
