import axios from 'axios';

export const API_URL = import.meta.env.DEV
  ? `http://${window.location.hostname}:8000`
  : window.location.origin;

export const httpClient = axios.create({
  baseURL: API_URL,
  timeout: 10000,
});
