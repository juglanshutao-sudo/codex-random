"""Build one print-ready original paper sculpture from a parameterised model."""
import argparse
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from artwork import sheet_art
from geometry import PRESETS, build
from sheets import placement_sheet, write_sheets


def pdf(target):
    if not shutil.which('inkscape') or not shutil.which('pdfunite'):
        raise ValueError('--pdf needs Inkscape and Poppler pdfunite on PATH')
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        pages = []
        for svg in [target/'placement.svg', *sorted(target.glob('cut-*.svg'))]:
            dest = Path(tmp)/(svg.stem+'.pdf')
            subprocess.run(['inkscape',str(svg),'--export-type=pdf',f'--export-filename={dest}'],
                           check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            pages.append(str(dest))
        subprocess.run(['pdfunite',*pages,str(target/'templates.pdf')],check=True)


def export(shape, output, settings, want_pdf):
    if output.exists():
        raise ValueError(f'output already exists: {output}. Choose a fresh directory.')
    aa,bb,joins = build(shape,**settings)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as staging:
        target = Path(staging)/'edition'
        target.mkdir()
        count = write_sheets(aa+bb,target,PRESETS[shape][3],settings)
        placement_sheet(aa,target,PRESETS[shape][3],settings)
        with (target/'joints.csv').open('w',newline='') as stream:
            data = csv.writer(stream)
            data.writerow(['A_fixed','B_descends','x_mm','y_mm','bottom_mm','top_mm','A_stop_mm','B_stop_mm','slot_width_mm'])
            for a,b,*numbers in joins:
                data.writerow([a,b,*[round(n,5) for n in numbers]])
        sheet_art(shape,aa,bb,joins,target,settings)
        if want_pdf:
            pdf(target)
        report = dict(shape=shape,settings=settings,units='mm',fixed=[p.id for p in aa],
                      descending_order=[p.id for p in bb],slot_pairs=len(joins),paper_pages=count+1,cut_pages=count,placement_guide="placement.svg",
                      orthogonal_pairs_checked=len(aa)*len(bb),sweep='continuous vertical translation; conservative polygon envelopes',
                      final_collisions=0,digital_only=True,
                      b_orientation={'near_end':'towards viewer on A01 side (-y)',
                                     'printed_face':'right from viewer (+x)', 'slots':'down (-z)'})
        (target/'model.json').write_text(json.dumps(report,indent=2)+'\n')
        target.rename(output)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('shape',choices=PRESETS)
    p.add_argument('output',type=Path,help='new output directory')
    p.add_argument('--width',type=float,help='full model width in mm')
    p.add_argument('--aspect',type=float,default=1,help='multiply silhouette height')
    p.add_argument('--spacing',type=float,default=12,help='centre-to-centre station distance in mm')
    p.add_argument('--thickness',type=float,default=.38,help='measured card thickness in mm')
    p.add_argument('--clearance',type=float,default=.16,help='total extra slot width in mm')
    p.add_argument('--relief',type=float,default=.08,help='gap between seated slot roots in mm')
    p.add_argument('--pdf',action='store_true',help='also export combined A4 vector PDF')
    args = vars(p.parse_args())
    shape,output,want_pdf = args.pop('shape'),args.pop('output'),args.pop('pdf')
    args['width'] = PRESETS[shape][0] if args['width'] is None else args['width']
    try:
        report = export(shape,output,args,want_pdf)
    except (ValueError,OSError,subprocess.CalledProcessError) as exc:
        p.exit(2,f'Cannot export: {exc}\n')
    print(f'{shape}: {len(report["fixed"])+len(report["descending_order"])} parts, '
          f'{report["slot_pairs"]} pairs, {report["paper_pages"]} A4 pages -> {output}')


if __name__=='__main__':
    main()
