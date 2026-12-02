"""V0. Run with pydicom and SimpleITK. The latter is an independent GDCM reader."""
import json
from pathlib import Path
import pydicom
import SimpleITK as sitk

from phantom import generate

root = generate("examples")
records = {}
for folder in ("regular", "shifted"):
    path = root / folder
    sources = {}
    for item in sorted(path.glob("*.dcm")):
        d = pydicom.dcmread(item, stop_before_pixels=True)
        sources[item.name] = {"patient_x": float(d.ImagePositionPatient[0]),
                              "patient_z": float(d.ImagePositionPatient[2]),
                              "instance": int(d.InstanceNumber)}
    ordered = [Path(p).name for p in sitk.ImageSeriesReader.GetGDCMSeriesFileNames(str(path))]
    records[folder] = {"name_order": list(sources), "GDCM_order": ordered, "raw": sources}
assert records["regular"]["GDCM_order"] == ["z.dcm", "a.dcm", "m.dcm"]
assert len({s["patient_z"] for s in records["shifted"]["raw"].values()}) == 1
print(json.dumps({"pydicom": pydicom.__version__, "SimpleITK": sitk.Version_VersionString(),
                  "workloads": records}, indent=2))
