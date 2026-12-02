"""Optional comparison: pass a local upstream python-comtrade checkout."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from clock import audit, read_cfg, read_dat


def main():
    ref = Path(sys.argv[1]) / "comtrade.py"
    spec = importlib.util.spec_from_file_location("comtrade_ref", ref)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    target = ROOT / "examples" / "switch.cfg"
    obj = module.Comtrade(ignore_warnings=True, use_double_precision=True)
    obj.load(str(target))
    with target.open() as c, target.with_suffix(".dat").open() as d:
        cfg = read_cfg(c)
        rows = audit(cfg, read_dat(d, cfg.channels))["rows"]
    ours = [int(row["inferred_us"]) for row in rows]
    theirs = [round(t * 1_000_000) for t in obj.time]
    assert ours == theirs
    print(f"python-comtrade {module.__version__}: {theirs} µs")
    print(f"clock.py inferred:         {ours} µs")
    print("All seven inferred times agree; DAT sample 5 independently has +6 µs residual.")


if __name__ == "__main__":
    main()
