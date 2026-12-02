"""Compare locally packed LL images to reduced-resolution OpenJPEG reference rasters."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from pyramid import AXIS_ORDERS, analyze, synthesize


def main():
    cases = json.loads((ROOT/'tests/openjpeg-ll.json').read_text())
    print('source,scale,LL_pixels,rows_first_differences,columns_first_differences')
    for case in cases:
        source, expected = case['source'],case['approximations']
        pyramids = [analyze(source,len(expected),axis_order=order) for order in AXIS_ORDERS]
        for scale,reference in enumerate(expected,1):
            differences = []
            for pyramid in pyramids:
                actual = synthesize(pyramid,scale)
                if [len(r) for r in actual] != [len(r) for r in reference]:
                    raise ValueError('shape differs from reference')
                differences.append(sum(a!=b for ra,rb in zip(actual,reference) for a,b in zip(ra,rb)))
            print(f"{len(source[0])}x{len(source)},{scale},{sum(map(len,reference))},{differences[0]},{differences[1]}")
            if differences[1]:
                raise ValueError('columns-first diverged from native reference')


if __name__ == '__main__':
    main()
