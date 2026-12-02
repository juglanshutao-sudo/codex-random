"""Validated configuration and finite identity capacity."""
from dataclasses import asdict, dataclass, fields
import math


class CourierError(ValueError):
    """Actionable configuration, input or artifact error."""


@dataclass(frozen=True)
class Config:
    seq_bits: int = 3
    epoch_bits: int = 16
    window: int = 4
    chunk_size: int = 64
    timeout: int = 25
    identity: str = "epoch"
    seed: int = 1
    data_loss: float = 0.0
    ack_loss: float = 0.0
    duplicate: float = 0.0
    corrupt: float = 0.0
    delay_min: int = 1
    delay_max: int = 5
    lifetime: int = 100
    max_time: int = 100000
    max_events: int = 200000

    def __post_init__(self):
        bounds = {"seq_bits": (1, 16), "epoch_bits": (1, 32),
                  "window": (1, 32768), "chunk_size": (1, 65535),
                  "timeout": (1, 10**9), "seed": (0, 2**64 - 1),
                  "delay_min": (1, 10**9), "delay_max": (1, 10**9),
                  "lifetime": (1, 10**9), "max_time": (1, 10**12),
                  "max_events": (1, 10000000)}
        for name, (lo, hi) in bounds.items():
            value = getattr(self, name)
            if type(value) is not int or not lo <= value <= hi:
                raise CourierError(f"{name} must be an integer in [{lo}, {hi}]")
        if self.window > self.space // 2:
            raise CourierError(f"window={self.window} exceeds half of sequence space {self.space}")
        if self.delay_min > self.delay_max:
            raise CourierError("delay_min must not exceed delay_max")
        if self.identity not in {"epoch", "seq-only"}:
            raise CourierError("identity must be 'epoch' or 'seq-only'")
        for name in ("data_loss", "ack_loss", "duplicate", "corrupt"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
                raise CourierError(f"{name} must be a finite probability in [0, 1]")

    @property
    def space(self):
        return 1 << self.seq_bits

    @property
    def capacity(self):
        return self.space * (1 << self.epoch_bits)

    def address(self, local_index):
        """Source indexing is local; only returned explicit identity is sent."""
        return (local_index // self.space if self.identity == "epoch" else 0,
                local_index % self.space)

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, value):
        if not isinstance(value, dict):
            raise CourierError("config must be an object")
        unknown = set(value) - {field.name for field in fields(cls)}
        if unknown:
            raise CourierError(f"unknown config keys: {', '.join(sorted(unknown))}")
        return cls(**value)

    def check_payload(self, payload):
        if not isinstance(payload, bytes):
            raise CourierError("payload must be bytes")
        if len(payload) > 16 * 1024 * 1024:
            raise CourierError("input exceeds the 16 MiB in-memory experiment limit")
        count = (len(payload) + self.chunk_size - 1) // self.chunk_size + 1
        if self.identity == "epoch" and count > self.capacity:
            raise CourierError(f"epoch capacity exhausted: {count} frames including FIN require more than {self.capacity} identities; increase epoch_bits or chunk_size")
        return count
