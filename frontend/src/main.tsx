import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.tsx'
import 'react-toastify/dist/ReactToastify.css';
import './assets/styles/global.scss'
import { ToastContainer } from 'react-toastify';
import { EcuConnectionProvider } from './contexts/EcuConnectionContext';
import { LogStreamProvider } from './contexts/LogStreamContext';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <EcuConnectionProvider>
      <LogStreamProvider>
        <App />
      </LogStreamProvider>
    </EcuConnectionProvider>
    <ToastContainer position="bottom-right" autoClose={3000} theme="dark" />
  </React.StrictMode>,
)
