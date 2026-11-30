#!/usr/bin/env python3
"""New recovery helper (2026-11-30). Verifies independently recorded old hashes."""
from pathlib import Path
import hashlib
root=Path(__file__).resolve().parents[1]
expected={
    'exports/element-flight.lua':'3fdb473821a887c2f84ce0806c3d50f4efd904b6d6dc8cf46fb426191e8f6b56',
    'assets/project.save.json':'b1bb47eba6f64bddeb78971c6b52920cbc2628bcd2a1261884df34665cc7ad06',
}
for relative,sha in expected.items():
    data=(root/relative).read_bytes()
    actual=hashlib.sha256(data).hexdigest()
    assert actual==sha, f'Hash mismatch: {relative}: {actual}'
    print(f'VERIFIED ORIGINAL BY HISTORICAL SHA256: {relative} ({len(data)} bytes) {actual}')
