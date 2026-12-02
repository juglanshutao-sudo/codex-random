"""Expected red: deleting an early choice retargets a later tx-indexed fault."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from window_courier.config import Config
from window_courier.simulation import simulate


def experiment():
    config = Config(seq_bits=2, window=1, chunk_size=1, timeout=10,
                    delay_min=1, delay_max=1)
    duplicate = {"match": {"tx": 1}, "copies": [{"delay": 1}, {"delay": 2}]}
    loss = {"match": {"tx": 4}, "copies": []}
    original = simulate(b"ab", config, {"schema": "window-courier-faults-v1", "rules": [duplicate, loss]})
    edited = simulate(b"ab", config, {"schema": "window-courier-faults-v1", "rules": [loss]})
    before = next(d for d in original.decisions if not d["copies"])
    after = next(d for d in edited.decisions if not d["copies"])
    print(f"original tx=4 kind={before['kind']} wire={before['wire_hex']}", flush=True)
    print(f"edited   tx=4 kind={after['kind']} wire={after['wire_hex']}", flush=True)
    assert before["wire_hex"] == after["wire_hex"], "same tx number no longer identifies the same packet"


if __name__ == "__main__":
    experiment()
