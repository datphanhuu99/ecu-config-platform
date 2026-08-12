import { isAxiosError } from 'axios';

export const getErrorMessage = (err: unknown, fallback: string): string => {
  if (isAxiosError(err) && typeof err.response?.data?.detail === 'string') {
    return err.response.data.detail;
  }
  return fallback;
};
