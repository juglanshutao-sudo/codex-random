"""Compare the two route renders from *The Hinge* after independent WAV/CSV readback."""
import json
import sys
from pathlib import Path
from readback import inspect


def compare(buffered, direct):
    report = {}
    for folder, expected in ((buffered, "reservoir"), (direct, "direct")):
        checked = inspect(folder)
        manifest = json.loads((folder/"performance.json").read_text())
        if manifest["wind"] != expected:
            raise ValueError(f"expected {expected} wind in {folder}")
        quiet_frames = sum(b-a for a,b in manifest["unpowered_under_load_frames"])
        report[expected] = {
            "frames": checked["frames"], "duration_s": checked["seconds"],
            "unpowered_under_load_s": quiet_frames/checked["rate_hz"],
            "pumped": manifest["total_pumped"], "spent": manifest["total_spent"],
            "spilled": manifest["total_spilled"], "cue_rms_dbfs": checked["cue_rms_dbfs"],
            "max_row_conservation_error": checked["largest_row_balance_error"]
        }
    return report


if __name__=="__main__":
    print(json.dumps(compare(Path(sys.argv[1]), Path(sys.argv[2])),indent=2))
