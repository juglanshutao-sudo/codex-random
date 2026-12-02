"""Original tiny monochrome phantoms. All UIDs and pixel values are artificial."""
from pathlib import Path
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import CTImageStorage, ExplicitVRLittleEndian, ImplicitVRLittleEndian

ROOT = "2.25.224816500310114208806376358501175013"
ORIENTATION = (0, 1, 0, 0, 0, 1)


def write_slice(path, number, position, orientation=ORIENTATION, *, series=1,
                frame=1, implicit=False, **attributes):
    uid = f"{ROOT}.4.{number}"
    meta = FileMetaDataset()
    meta.TransferSyntaxUID = ImplicitVRLittleEndian if implicit else ExplicitVRLittleEndian
    meta.MediaStorageSOPClassUID = CTImageStorage
    meta.MediaStorageSOPInstanceUID = uid
    ds = FileDataset(str(path), {}, file_meta=meta, preamble=bytes(128))
    ds.SOPClassUID = CTImageStorage
    ds.SOPInstanceUID = uid
    ds.StudyInstanceUID = ROOT + ".1"
    ds.SeriesInstanceUID = f"{ROOT}.2.{series}"
    ds.FrameOfReferenceUID = f"{ROOT}.3.{frame}"
    ds.Modality = "CT"
    ds.PatientID = "PHANTOM"
    ds.PatientName = "SYNTHETIC"
    ds.InstanceNumber = 99 - number
    ds.ImageOrientationPatient = [format(x, ".12g") for x in orientation]
    ds.ImagePositionPatient = [format(x, ".12g") for x in position]
    ds.Rows, ds.Columns = 2, 2
    ds.PixelSpacing = ["0.8", "0.8"]
    ds.SliceThickness = "9"
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.SamplesPerPixel, ds.BitsAllocated, ds.BitsStored = 1, 8, 8
    ds.HighBit, ds.PixelRepresentation = 7, 0
    ds.PixelData = bytes([number % 256] * 4)
    for key, value in attributes.items():
        if value is None:
            delattr(ds, key)
        else:
            setattr(ds, key, value)
    ds.save_as(path, enforce_file_format=True)


def generate(root):
    root = Path(root)
    for folder in ["regular", "shifted"]:
        (root / folder).mkdir(parents=True, exist_ok=True)
    for name, number, depth in [("z.dcm", 1, 0), ("a.dcm", 2, 2), ("m.dcm", 3, 4)]:
        write_slice(root / "regular" / name, number, (depth, 0, 9), implicit=number == 2)
    for name, number, depth in [("d.dcm", 11, 0), ("b.dcm", 12, 2), ("c.dcm", 13, 2), ("a.dcm", 14, 6)]:
        write_slice(root / "shifted" / name, number, (depth, depth / 8, 0),
                    series=2, implicit=number == 13)
    return root


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Write seven synthetic CT slices for the demo.")
    parser.add_argument("directory", type=Path)
    generate(parser.parse_args().directory)
