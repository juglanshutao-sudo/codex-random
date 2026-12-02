"""Fixed-point arithmetic for min/max buying policies."""
import re
from dataclasses import dataclass

SCALE = 1_000_000


class InvalidInput(ValueError):
    """A snapshot or planning argument cannot be interpreted safely."""


def quantity(text: str) -> int:
    """Read a nonnegative decimal number into millionths of the issue unit."""
    if not re.fullmatch(r'[0-9]{1,18}(?:\.[0-9]{1,6})?', text):
        raise InvalidInput(f"expected nonnegative decimal (18 whole, 6 fractional digits max), got {text!r}")
    whole, _, fraction = text.partition('.')
    return int(whole) * SCALE + int(fraction.ljust(6, '0'))


def units(value: int) -> str:
    whole, remainder = divmod(abs(value), SCALE)
    magnitude = f"{whole}.{remainder:06d}".rstrip('0').rstrip('.')
    return ('-' if value < 0 else '') + magnitude


@dataclass(frozen=True)
class Policy:
    bin: str
    sku: str
    supplier: str
    issue_unit: str
    pack_unit: str
    pack_size: int
    min_packs: int
    on_hand: int
    minimum: int
    target: int


def decide(policy: Policy, inbound: int, reserved: int) -> dict:
    available = policy.on_hand + inbound - reserved
    triggered = available < policy.minimum
    needed = policy.target - available if triggered else 0
    packs_to_target = (needed + policy.pack_size - 1) // policy.pack_size
    packs = max(policy.min_packs, packs_to_target) if triggered else 0
    ordered = packs * policy.pack_size
    after_receipt = available + ordered
    return {
        'supplier': policy.supplier, 'bin': policy.bin, 'sku': policy.sku,
        'decision': 'order' if triggered else 'hold',
        'issue_unit': policy.issue_unit, 'on_hand': units(policy.on_hand),
        'inbound': units(inbound), 'reserved': units(reserved), 'available': units(available),
        'minimum': units(policy.minimum), 'target': units(policy.target),
        'target_shortfall_if_triggered': units(needed),
        'pack_unit': policy.pack_unit, 'pack_size': units(policy.pack_size),
        'min_packs': policy.min_packs, 'packs_to_target': packs_to_target,
        'order_packs': packs, 'order_issue_units': units(ordered),
        'after_receipt': units(after_receipt), 'above_target': units(max(0, after_receipt - policy.target)),
    }
