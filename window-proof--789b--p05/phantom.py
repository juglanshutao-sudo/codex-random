"""Deterministic, geometry-only Secondary Capture pixel fixture."""
import argparse
from io import BytesIO
from pathlib import Path
import numpy as np
from pydicom import dcmwrite
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import SecondaryCaptureImageStorage, ExplicitVRLittleEndian


def phantom():
    meta = FileMetaDataset()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    meta.MediaStorageSOPInstanceUID = "2.25.184397414156950261722510946705263779593"
    ds = FileDataset(None, {}, file_meta=meta, preamble=bytes(128))
    ds.SOPClassUID = meta.MediaStorageSOPClassUID
    ds.SOPInstanceUID = meta.MediaStorageSOPInstanceUID
    ds.Modality = "OT"
    ds.ConversionType = "SYN"
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.BitsAllocated, ds.BitsStored, ds.HighBit, ds.PixelRepresentation = 16, 12, 11, 1
    ds.Rows, ds.Columns = 96, 256
    ds.RescaleSlope, ds.RescaleIntercept = 0.5, -32
    ds.WindowCenter, ds.WindowWidth = [0, 0, 64], [1024, 1, 128.5]
    y, x = np.indices((ds.Rows, ds.Columns))
    ramp = -2048 + np.rint(x * 4095 / 255).astype(int)
    steps = (x // 16 - 8) * 128
    ring = np.where((x - 128)**2 + (y - 78)**2 < 13**2, 100,
                    np.where((x // 16) % 2, 62, 64))
    vals = np.where(y < 32, ramp, np.where(y < 60, steps, ring))
    ds.PixelData = ((vals & 0xfff) | 0xa000).astype("<u2").tobytes()
    return ds


def serialize(ds):
    buf = BytesIO()
    dcmwrite(buf, ds, enforce_file_format=True)
    return buf.getvalue()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    dest = ap.parse_args().output
    try:
        payload = serialize(phantom())
        with dest.open("xb") as f:
            f.write(payload)
    except OSError as exc:
        ap.exit(2, f"sample: {exc}\n")
    print(f"Synthetic monochrome fixture: {dest}")
