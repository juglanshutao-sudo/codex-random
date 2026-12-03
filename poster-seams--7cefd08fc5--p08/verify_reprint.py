"""Offline, independent comparison of replacement and full-sheet PDFs."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import fitz
from PIL import Image

ROOT=Path(__file__).resolve().parent


def cli(*args, success=True):
    process = subprocess.run([sys.executable, *map(str,args)],text=True,capture_output=True)
    assert (process.returncode == 0) == success, process.stdout + process.stderr
    return process.stdout.strip() or process.stderr.strip()


def main():
    with tempfile.TemporaryDirectory() as name:
        tmp=Path(name)
        jpg=tmp/"portrait.jpg"
        # Mutate orientation to exercise a job that no longer has its original JPEG at reprint time.
        with Image.open(ROOT/"examples/wave-field.png") as im:
            tags=Image.Exif()
            tags[274]=6
            im.convert("RGB").save(jpg,quality=90,exif=tags)
        job=tmp/"archive"
        cli(ROOT/"poster.py",jpg,"--width",340,"--custom",202,275,"--margins",7,9,13,11,
            "--overlap",14.5,"--orientation","portrait","--out",job)
        original=job/"tiles.pdf"
        manifest=json.loads((job/"manifest.json").read_text())
        digest=sha256(original.read_bytes()).hexdigest()
        assert manifest["tiles_pdf_sha256"] == digest
        with fitz.open(job/"assembly.pdf") as assembly:
            assert "Tile stock: Custom | 202 x 275 mm | portrait" in assembly[0].get_text()
        jpg.unlink()
        wanted=[manifest["tiles"][-1]["id"],manifest["tiles"][1]["id"]]
        output=tmp/"replacements.pdf"
        message=cli(ROOT/"reprint.py",original,*wanted,"--out",output)
        checks=[]
        with fitz.open(original) as src, fitz.open(output) as dst:
            assert len(src) == len(manifest["tiles"]) and len(dst)==len(wanted)<len(src)
            assert digest in dst.metadata["subject"]
            for i,key in enumerate(wanted):
                index=next(j for j,t in enumerate(manifest["tiles"]) if t["id"]==key)
                before,after=src[index],dst[i]
                assert after.mediabox==before.mediabox and after.cropbox==before.cropbox
                assert after.rotation==before.rotation and after.get_text()==before.get_text()
                assert key in after.get_text()
                matrix=fitz.Matrix(1.5,1.5)
                a,b=[page.get_pixmap(matrix=matrix,alpha=False) for page in (before,after)]
                assert a.samples==b.samples
                checks.append({"tile":key,"source_page":index+1,"replacement_page":i+1,"raster_px":[a.width,a.height],
                               "pixel_differences":0,"raster_sha256":sha256(b.samples).hexdigest()})
        retry=tmp/"retry.pdf"
        cli(ROOT/"reprint.py",original,*wanted,"--out",retry)
        assert output.read_bytes()==retry.read_bytes()
        archive=output.read_bytes()
        cli(ROOT/"reprint.py",original,*wanted,"--out",output,success=False)
        assert archive==output.read_bytes()
        for selections in [["R91C92"],[wanted[0],wanted[0]]]:
            bogus=tmp/"bad.pdf"
            cli(ROOT/"reprint.py",original,*selections,"--out",bogus,success=False)
            assert not bogus.exists()
        wrong=tmp/"mismatched.json"
        wrong.write_text((ROOT/"examples/v3/manifest.json").read_text())
        mismatched=cli(ROOT/"reprint.py",original,wanted[0],"--manifest",wrong,"--out",tmp/"bad.pdf",success=False)
        assert "checksum does not match" in mismatched and not (tmp/"bad.pdf").exists()
        legacy=cli(ROOT/"reprint.py",ROOT/"examples/print/tiles.pdf","R2C1","--out",tmp/"old.pdf")
        assert "no archived checksum" in legacy
        with fitz.open(tmp/"old.pdf") as doc:
            assert len(doc)==1 and "R2C1" in doc[0].get_text()
        print(json.dumps({"full_pages":len(manifest["tiles"]),"requested_order":wanted,
                          "full_job":message.split(". "+str(output))[0],"render_checks":checks,
                          "byte_identical_rerun":True,"no_source_image_at_reprint":True,
                          "wrong_manifest_rejected":True,"duplicate_unknown_and_overwrite_rejected":True,
                          "legacy_manifest_verified_structurally":True},indent=2))


if __name__=="__main__":
    main()
