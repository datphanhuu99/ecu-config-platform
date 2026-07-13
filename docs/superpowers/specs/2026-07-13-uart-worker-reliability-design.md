# UART Worker Reliability Design

## Goal

Make UART transmission and RX worker lifecycle bounded and truthful: the TUI must not wait forever on serial writes,
must not report unsent data as transmitted, and must retain a functioning RX worker across disconnect/reconnect cycles.

## Scope

This design covers the approved Phase 1 runtime categories:

- `serial-io`: bounded writes and explicit send results.
- `uart-worker`: deterministic stop, bounded shutdown, and reliable restart.
- `tui-context`: accurate status propagation from the controller without moving serial I/O ownership into the UI.

Protocol framing, YAML persistence, navigation, and monitor performance remain out of scope.

## Considered Approaches

### 1. Minimal flags and `join()`

Keep the `running` boolean, add `join()` in `disconnect()`, and add `write_timeout`.

- Advantage: smallest diff.
- Drawback: the boolean is shared without synchronization, reconnect can still race with stop/start decisions, and tests
  must depend on timing.

### 2. Stop event plus controller lifecycle lock — selected

Use a `threading.Event` as the worker stop signal and a controller lock to serialize connect/disconnect decisions. Stop
the worker, close the serial port to unblock I/O, then join with a bounded timeout. Create a fresh worker for each new
connection after the previous worker is confirmed stopped.

- Advantage: explicit lifecycle state, deterministic tests, and a surgical change within existing ownership boundaries.
- Drawback: adds a small amount of synchronization code.

### 3. Dedicated serial service thread with TX queue

Move both RX and TX to one long-lived service thread and send through a queue.

- Advantage: isolates all serial I/O from the TUI and serializes port access.
- Drawback: broader architectural change than Phase 1 requires and would alter more interfaces and shutdown paths.

Approach 2 is selected because it fixes the confirmed races without introducing a new transport architecture.

## Component Design

### `SerialManager`

- Configure pyserial with the existing `timeout=0.1` read bound and a finite `write_timeout` supplied through the
  constructor. The default will be `0.5` seconds.
- `send_raw(data)` returns `(success: bool, message: str)`.
- A disconnected send returns failure without calling pyserial.
- Serial timeout and write exceptions return failure with diagnostic text; successful writes must account for the full
  byte count before logging TX.
- `disconnect()` remains idempotent and closes an open serial handle even when state flags are stale.

The 500 ms write timeout is long relative to expected small ECU command frames while remaining short enough to avoid a
noticeable TUI freeze. This does not change baud rate, framing, byte order, or firmware compatibility.

### `RXWorker`

- Replace the mutable `running` loop flag with a private stop event.
- `stop()` sets the event and does not block.
- The receive loop uses interruptible event waits instead of unconditional sleeps so shutdown is prompt.
- Exceptions remain visible through `SerialManager.log`, but the backoff wait is interruptible.
- `running` may remain as a read-only compatibility property if existing UI/controller code requires it; lifecycle
  decisions must use `is_alive()` and the stop event rather than Python thread internals.

### `UARTController`

- A lifecycle lock serializes `connect()` and `disconnect()`.
- Worker creation moves to a private factory method; no code inspects `Thread._started`.
- On connect success, the controller starts a fresh worker unless the current worker is alive and accepting work.
- On disconnect, request worker stop, close serial to unblock the read, and join for at most `0.5` seconds. A timeout is
  reported as an error rather than blocking shutdown indefinitely.
- `send_text()` and `send_command()` return `False` when transport fails and only emit `TX` after a successful write.
- Packing and framing failures remain separate from transport failures in user-visible messages.

## Runtime Flow

### Connect

1. Acquire the controller lifecycle lock.
2. Open the serial port.
3. Confirm no previous worker is still alive.
4. Create and start a new RX worker.
5. Publish connected status.

If a previous worker failed to stop within the bound, close the newly opened port and return a connection failure. This
prevents two workers from sharing one serial transport.

### Disconnect

1. Acquire the controller lifecycle lock.
2. Signal the RX worker to stop.
3. Close the serial port, unblocking a pending read.
4. Join the worker for at most 500 ms.
5. Publish either clean disconnect or bounded-shutdown failure.

### Send

1. Pack/frame data where applicable.
2. Ask `SerialManager` to send it.
3. Publish `TX` only after the complete frame is written and logged.
4. Publish `ERROR` and return `False` for disconnected, timeout, partial-write, or driver-error outcomes.

## Error Handling

- Errors must contain the operation and serial cause without exposing stack traces in the TUI.
- Logging failure after a successful write is reported separately; it must not turn an already-transmitted frame into a
  retryable transport failure.
- Disconnect remains safe to call when the port never opened or was already closed.
- No shutdown operation may wait indefinitely.

## Verification

Automated regression tests will use fake serial managers/ports and cover:

- disconnected sends return failure and produce no TX status;
- successful sends return success and report TX once;
- write timeout and driver exceptions surface as controller errors;
- connect starts exactly one worker;
- disconnect stops and joins the worker within the bound;
- immediate disconnect/reconnect produces a fresh live worker;
- repeated disconnect is harmless;
- existing protocol and UI tests remain green.

Commands:

```bash
rtk python -m unittest discover -v
rtk python -m compileall main.py uart protocol ui
rtk python main.py --help
```

Hardware verification remains a gap until an ECU or serial loopback is available. A manual follow-up should exercise a
real disconnect/reconnect cycle and an RTS/CTS-stalled write.

## Documentation Impact

Implementation should update:

- `docs/architecture/README.md` with bounded TX and worker lifecycle ownership.
- `docs/session_notes.md` with verification results and the remaining hardware gap.

No README protocol update is needed because framing and CLI usage do not change.
