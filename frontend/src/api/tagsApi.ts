import { httpClient } from './httpClient';

const API_BASE_V1 = '/api/v1';

export const tagsApi = {
  /** Every distinct tag used across TX and RX commands, for the tag input's autocomplete. */
  getTags: () => httpClient.get<string[]>(`${API_BASE_V1}/tags`),
};
