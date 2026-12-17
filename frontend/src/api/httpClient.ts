import axios from 'axios';

export const API_URL = import.meta.env.DEV
  ? `http://${window.location.hostname}:8000`
  : window.location.origin;

export const httpClient = axios.create({
  baseURL: API_URL,
  timeout: 10000,
  // The backend identifies the operator by the ecu_session cookie. In dev the
  // API sits on another port (another origin), where the browser drops cookies
  // unless asked — each request would then be a new operator, so a successful
  // connect would never show up in the next status poll.
  withCredentials: true,
});
