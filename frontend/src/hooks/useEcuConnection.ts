import { useState, useEffect, useCallback } from 'react';
import { toast } from 'react-toastify';
import { ecuApi } from '../api/ecuApi';
import { EcuStatusData } from '../types';
import { getErrorMessage } from '../utils/errorUtils';

/** Poll fast while the backend answers, back off once it stops. */
const POLL_HEALTHY_MS = 2000;
const POLL_UNREACHABLE_MS = 15000;
const SAVED_PORTS_KEY = 'ecu.saved-ports';
const PORT_BAUDRATES_KEY = 'ecu.port-baudrates';
const PORT_LAST_USED_KEY = 'ecu.port-last-used';

const readStored = <T>(key: string, fallback: T): T => {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
};

const writeStored = (key: string, value: unknown): void => {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* storage blocked or full — the list just won't survive a reload */
  }
};

/**
 * Single source for the UART link state: current status (polled), the list of
 * ports the machine exposes, and the connect/disconnect actions.
 */
export const useEcuConnection = () => {
  const [status, setStatus] = useState<EcuStatusData | null>(null);
  const [ports, setPorts] = useState<string[]>([]);
  // Ports another operator (another browser/tab session) already holds.
  const [busyPorts, setBusyPorts] = useState<string[]>([]);
  const [isScanning, setIsScanning] = useState(false);
  // Ports a scan cannot see (virtual PTYs, remote adapters) are remembered once
  // they connect, the way a phone keeps a Wi-Fi network it has joined.
  const [savedPorts, setSavedPorts] = useState<string[]>(() => readStored<string[]>(SAVED_PORTS_KEY, []));
  // Each ECU runs at its own fixed rate, so the choice belongs to the port, not
  // to the screen. Stored alongside the port for the same reason a saved
  // network keeps its password.
  const [baudrateByPort, setBaudrateByPort] = useState<Record<string, number>>(
    () => readStored<Record<string, number>>(PORT_BAUDRATES_KEY, {}),
  );

  useEffect(() => { writeStored(SAVED_PORTS_KEY, savedPorts); }, [savedPorts]);
  useEffect(() => { writeStored(PORT_BAUDRATES_KEY, baudrateByPort); }, [baudrateByPort]);

  // When each port last connected (epoch ms) — lets the list put the ones in
  // regular use first.
  const [lastUsedByPort, setLastUsedByPort] = useState<Record<string, number>>(
    () => readStored<Record<string, number>>(PORT_LAST_USED_KEY, {}),
  );
  useEffect(() => { writeStored(PORT_LAST_USED_KEY, lastUsedByPort); }, [lastUsedByPort]);

  const fetchStatus = useCallback(async (): Promise<boolean> => {
    try {
      const res = await ecuApi.getStatus();
      setStatus(res.data.status);
      // Someone else may take or release a port at any time; keep the rows
      // honest. A failed lookup must not blank the status pill, so it is separate.
      ecuApi.getPorts().then(portsRes => setBusyPorts(portsRes.data.busy_ports)).catch(() => undefined);
      return true;
    } catch {
      // Losing the backend must not leave a stale "CONNECTED" pill on screen —
      // we cannot know the UART state once the server is unreachable.
      setStatus(null);
      return false;
    }
  }, []);

  const scanPorts = useCallback(async () => {
    setIsScanning(true);
    try {
      const res = await ecuApi.getPorts();
      setPorts(res.data.ports);
      setBusyPorts(res.data.busy_ports);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Failed to load available ports'));
    } finally {
      setIsScanning(false);
    }
  }, []);

  useEffect(() => {
    scanPorts();

    let cancelled = false;
    let timer: number | undefined;

    const tick = async () => {
      const reachable = await fetchStatus();
      if (cancelled) return;
      timer = window.setTimeout(tick, reachable ? POLL_HEALTHY_MS : POLL_UNREACHABLE_MS);
    };

    tick();
    return () => {
      cancelled = true;
      if (timer !== undefined) window.clearTimeout(timer);
    };
  }, [fetchStatus, scanPorts]);

  const connect = useCallback(async (port: string, baudrate: number) => {
    try {
      await ecuApi.connect(port, baudrate);
      // Only a port that actually opened is worth remembering.
      setSavedPorts(previous => (previous.includes(port) ? previous : [...previous, port]));
      setLastUsedByPort(previous => ({ ...previous, [port]: Date.now() }));
      toast.success(`Connected to ${port} @ ${baudrate} bps`);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Connection failed'));
    } finally {
      fetchStatus();
    }
  }, [fetchStatus]);

  const disconnect = useCallback(async () => {
    try {
      await ecuApi.disconnect();
      toast.success('Disconnected successfully');
    } catch (err) {
      toast.error(getErrorMessage(err, 'Disconnection failed'));
    } finally {
      fetchStatus();
    }
  }, [fetchStatus]);

  const setPortBaudrate = useCallback((port: string, baudrate: number) => {
    setBaudrateByPort(previous => ({ ...previous, [port]: baudrate }));
  }, []);

  const forgetPort = useCallback((port: string) => {
    setSavedPorts(previous => previous.filter(saved => saved !== port));
    setBaudrateByPort(previous => {
      const { [port]: _forgotten, ...rest } = previous;
      return rest;
    });
    setLastUsedByPort(previous => {
      const { [port]: _forgotten, ...rest } = previous;
      return rest;
    });
  }, []);

  return {
    status, ports, busyPorts, savedPorts, isScanning, scanPorts, connect, disconnect,
    baudrateByPort, lastUsedByPort, setPortBaudrate, forgetPort,
  };
};

export type EcuConnection = ReturnType<typeof useEcuConnection>;
