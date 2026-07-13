# UART Worker Reliability Implementation Plan

> **For agentic workers:** Implement task-by-task with a red-green-refactor cycle. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make UART writes bounded and truthful, and make RX worker disconnect/reconnect deterministic.

**Architecture:** `SerialManager` owns bounded pyserial I/O and reports explicit results. `RXWorker` owns an event-driven receive loop. `UARTController` serializes lifecycle changes, creates fresh workers after a completed stop, and translates transport results into UI status callbacks.

**Tech Stack:** Python 3, `threading`, pyserial, `unittest`.

---

### Task 1: Bounded serial send contract

**Goal:** Ensure serial sends return explicit success/failure and cannot block indefinitely.

**Files:**
- Modify: `uart/serial_manager.py`
- Modify: `uart/controller.py`
- Create: `tests/test_uart_lifecycle.py`

**Acceptance Criteria:**
- [x] Pyserial is opened with `write_timeout=0.5` by default.
- [x] Disconnected, timed-out, partial, and failed writes return failure.
- [x] Controller emits `TX` only for a complete successful write.
- [x] `send_text()` and `send_command()` return `False` on transport failure.

**Verify:** `rtk python -m unittest tests.test_uart_lifecycle -v` → all Task 1 tests pass.

**Steps:**

- [x] Add fake serial-port tests that assert constructor timeout forwarding and `(success, message)` results for disconnected, complete, partial, and timed-out writes.
- [x] Add controller tests that register a status callback, inject a fake transport result, and assert failure produces `ERROR` without `TX`.
- [x] Run the tests and confirm the current implementation fails the new contract.
- [x] Add `write_timeout` to `SerialManager`, implement full-write validation, and keep logging failure separate from transport success.
- [x] Propagate the result through controller send methods and run the focused tests until green.

### Task 2: Deterministic RX worker lifecycle

**Goal:** Stop and restart RX cleanly without relying on private `Thread` internals or timing races.

**Files:**
- Modify: `uart/rx_worker.py`
- Modify: `uart/controller.py`
- Modify: `tests/test_uart_lifecycle.py`

**Acceptance Criteria:**
- [x] Worker stop uses `threading.Event` and interruptible waits.
- [x] Disconnect closes transport and joins for no more than 0.5 seconds.
- [x] Immediate reconnect creates one fresh live worker.
- [x] A still-alive previous worker blocks reconnect instead of allowing two readers.
- [x] Repeated disconnect is safe.

**Verify:** `rtk python -m unittest tests.test_uart_lifecycle -v` → all lifecycle tests pass.

**Steps:**

- [x] Add a fake serial manager and tests for connect, disconnect, immediate reconnect, repeated disconnect, and bounded join failure.
- [x] Run the lifecycle tests and confirm the reconnect regression fails before implementation.
- [x] Replace the worker boolean with a stop event and replace sleeps with `Event.wait()`.
- [x] Add controller lifecycle locking, a worker factory, bounded join, and explicit failure when a prior worker remains alive.
- [x] Run focused tests and then the full suite.

### Task 3: Runtime documentation and final verification

**Goal:** Document the new ownership and record verification evidence without changing protocol contracts.

**Files:**
- Modify: `docs/architecture/README.md`
- Modify: `docs/session_notes.md`

**Acceptance Criteria:**
- [x] Architecture describes bounded TX and event-driven worker shutdown/restart.
- [x] Session notes record automated checks and the hardware verification gap.
- [x] No command ID, payload, CRC, COBS, endian, preset, or log format changes occur.

**Verify:**

```bash
rtk python -m unittest discover -v
rtk python -m compileall main.py uart protocol ui
rtk python main.py --help
rtk git diff --check
```

Expected: all tests pass, compilation/help succeed, and diff check reports no errors.
