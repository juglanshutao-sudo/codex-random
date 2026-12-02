"""Recreate original synthetic binary fixtures; no external copyrighted data."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
for name, data in {"payload.bin": bytes(range(256))*2+b"!", "alias.bin": bytes(range(12))}.items():
    (ROOT / "examples" / name).write_bytes(data)
    print(f"{name}: {len(data)} bytes")
