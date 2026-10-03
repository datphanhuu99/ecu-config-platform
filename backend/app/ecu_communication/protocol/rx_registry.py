import logging
import threading
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from uuid import UUID
from sqlmodel import Session

from app.models.rx_command import RxCommand, RxPayloadType
from app.repositories import rx_command_repo

logger = logging.getLogger(__name__)

@dataclass(frozen=True)
class RxPayloadOptionBitSnapshot:
    name: str
    start_bit: int

@dataclass(frozen=True)
class RxPayloadOptionSnapshot:
    name: str
    size: Optional[int]
    bits: List[RxPayloadOptionBitSnapshot]

@dataclass(frozen=True)
class RxPayloadSnapshot:
    sequence: int
    name: str
    type: RxPayloadType
    size: Optional[int]
    options: List[RxPayloadOptionSnapshot]

@dataclass(frozen=True)
class RxCommandSnapshot:
    id: UUID
    opcode: int
    name: str
    expected_length: int
    payloads: List[RxPayloadSnapshot]


def calculate_expected_length(command: RxCommand) -> int:
    """Calculate the total expected byte length of an RX command's payload."""
    total = 0
    for payload in command.payloads:
        if payload.type == RxPayloadType.INPUT:
            total += payload.size if payload.size is not None else 0
        elif payload.type == RxPayloadType.SELECT:
            for opt in payload.options:
                total += opt.size if opt.size is not None else 0
    return total


def build_snapshot(cmd: RxCommand) -> RxCommandSnapshot:
    payloads = []
    for p in cmd.payloads:
        options = []
        for o in p.options:
            bits = [RxPayloadOptionBitSnapshot(name=b.name, start_bit=b.start_bit) for b in o.bits]
            options.append(RxPayloadOptionSnapshot(name=o.name, size=o.size, bits=bits))
        payloads.append(
            RxPayloadSnapshot(
                sequence=p.sequence,
                name=p.name,
                type=p.type,
                size=p.size,
                options=options
            )
        )
    return RxCommandSnapshot(
        id=cmd.id,
        opcode=cmd.opcode,
        name=cmd.name,
        expected_length=calculate_expected_length(cmd),
        payloads=payloads
    )

class RxRegistry:
    """
    In-memory registry of configured RX commands.
    Enables O(1) in-process lookups in the RxDispatcher thread without database I/O.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._commands_by_opcode: Dict[int, List[RxCommandSnapshot]] = {}

    def load_all(self, db: Session) -> None:
        """Load all commands from the database on startup."""
        commands = rx_command_repo.get_all_rx_commands_full(db)
        new_map: Dict[int, List[RxCommandSnapshot]] = {}

        for cmd in commands:
            new_map.setdefault(cmd.opcode, []).append(build_snapshot(cmd))

        with self._lock:
            self._commands_by_opcode = new_map

        logger.info("RxRegistry loaded %d RX commands into in-memory cache.", len(commands))

    def sync_command(self, command: RxCommand) -> None:
        """Add or update an RX command in cache."""
        snapshot = build_snapshot(command)
        with self._lock:
            # Remove any existing instance with this ID (handles opcode change)
            for op, cmd_list in self._commands_by_opcode.items():
                self._commands_by_opcode[op] = [c for c in cmd_list if c.id != snapshot.id]

            self._commands_by_opcode.setdefault(snapshot.opcode, []).append(snapshot)
            # Clean up empty opcode entries
            self._commands_by_opcode = {k: v for k, v in self._commands_by_opcode.items() if v}

        logger.debug("RxRegistry synced command id=%s, opcode=0x%02X.", snapshot.id, snapshot.opcode)

    def remove_command(self, command_id: UUID) -> None:
        """Remove an RX command by ID from cache."""
        with self._lock:
            for op, cmd_list in list(self._commands_by_opcode.items()):
                self._commands_by_opcode[op] = [c for c in cmd_list if c.id != command_id]
                if not self._commands_by_opcode[op]:
                    del self._commands_by_opcode[op]

        logger.debug("RxRegistry removed command id=%s.", command_id)

    def find_command(self, opcode: int, data_len: int) -> Tuple[Optional[RxCommandSnapshot], Optional[str]]:
        """
        Find a matching RxCommandSnapshot by opcode and data length.
        Returns (command, warning_message):
        - If not registered: (None, None)
        - If matched with correct length: (command, None)
        - If matched opcode but mismatched length: (command, warning)
        """
        with self._lock:
            candidates = list(self._commands_by_opcode.get(opcode, []))

        if not candidates:
            return None, None

        # 1. Try to find exact length match
        for cmd in candidates:
            if cmd.expected_length == data_len:
                return cmd, None

        # 2. Opcode found, but length mismatched -> return first candidate with warning
        primary_cmd = candidates[0]
        warning = (
            f"Command '{primary_cmd.name}' (opcode 0x{opcode:02X}) found, but received data length "
            f"({data_len} bytes) does not match configured length ({primary_cmd.expected_length} bytes)."
        )
        return primary_cmd, warning

    def clear(self) -> None:
        """Clear cache (used mainly in tests)."""
        with self._lock:
            self._commands_by_opcode.clear()


# Process-wide singleton
rx_registry = RxRegistry()
