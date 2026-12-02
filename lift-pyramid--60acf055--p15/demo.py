"""Run a photo round trip, a detail edit, and an independent saved-output audit."""
import argparse
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,help='a new directory for all generated files')
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    root = args.output
    shutil.copyfile(ROOT/'examples/camera-127x125.pgm', root/'camera.pgm')

    def run(*argv):
        print('$ python lift.py ' + shlex.join(argv), flush=True)
        subprocess.run([sys.executable,'-B',str(ROOT/'lift.py'),*argv],cwd=root,check=True)

    run('encode','camera.pgm','pyramid.json','--levels','3')
    run('inspect','pyramid.json')
    run('band','pyramid.json','1:HL','horizontal-high.json')
    run('decode','pyramid.json','restored.pgm')
    if (root/'camera.pgm').read_bytes() != (root/'restored.pgm').read_bytes():
        raise ValueError('reference P5 and reconstruction differ')
    print('Identical P5 header and all 15,875 raster bytes.',flush=True)
    run('decode','pyramid.json','approximation.json','--scale','2')
    run('diff','camera.pgm','restored.pgm','lossless-error.json')
    run('edit','pyramid.json','edited.json','--drop','1:HH','--set','2:HL:3:2:-40')
    run('decode','edited.json','edited-image.json')
    run('diff','camera.pgm','edited-image.json','edit-error.json')
    # This example's canonical P5 header has exactly three LF delimiters, then raw 8-bit samples.
    raster = (root/'camera.pgm').read_bytes().split(b'\n',3)[3]
    rebuilt = json.loads((root/'edited-image.json').read_text())
    actual = [v-a for a,v in zip(raster,(v for row in rebuilt for v in row))]
    report = json.loads((root/'edit-error.json').read_text())
    if (len(actual) != len(raster) or not any(actual)
            or [v for row in report['residual'] for v in row] != actual
            or (report['changed'],report['max_abs'],report['sse'])
            != (sum(v!=0 for v in actual), max(map(abs,actual)),sum(v*v for v in actual))):
        raise ValueError('published error report differs from saved pixels')
    print('Independent pixel-by-pixel residual audit passed.')


if __name__ == '__main__':
    main()
