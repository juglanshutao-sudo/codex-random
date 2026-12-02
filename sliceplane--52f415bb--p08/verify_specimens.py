"""Validate external CT/MR examples and reopen persisted reports in a separate process."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import pydicom
from pydicom.data import get_testdata_file
import SimpleITK as sitk

HERE = Path(__file__).resolve().parent


def gdcm_vector(reader, key):
    return [float(v) for v in reader.GetMetaData(key).split(chr(92))]


def verify():
    rows = []
    for name in ("CT_small.dcm", "MR_small.dcm", "MR_small_implicit.dcm"):
        source = Path(get_testdata_file(name))
        with tempfile.TemporaryDirectory(dir=HERE) as temp:
            out = Path(temp) / "reopened.json"
            proc = subprocess.run([sys.executable, "-B", str(HERE / "sliceplane.py"), str(source),
                                   "-o", str(out)], capture_output=True, text=True)
            if proc.returncode != 1:
                raise AssertionError((proc.returncode, proc.stdout, proc.stderr))
            report = json.loads(out.read_text(encoding="utf-8"))
            assert not report["rejected"] and len(report["stacks"]) == 1
            stack = report["stacks"][0]
            rec = stack["planes"][0]["members"][0]
            reader = sitk.ImageFileReader()
            reader.SetImageIO("GDCMImageIO")
            reader.SetFileName(str(source))
            reader.ReadImageInformation()
            pos = gdcm_vector(reader, "0020|0032")
            axes = gdcm_vector(reader, "0020|0037")
            assert rec["patient_position_mm"] == pos and rec["row_axis"] + rec["column_axis"] == axes
            assert stack["status"] == "insufficient"
            rows.append({"file": name, "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                         "gdcm_position_mm": pos, "gdcm_orientation": axes, "status": stack["status"],
                         "same_pose_in_reopened_report": True, "transfer_syntax": rec["transfer_syntax"]})
    return {"pydicom": pydicom.__version__, "SimpleITK": sitk.Version_VersionString(), "files": rows}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
