#!/usr/bin/env python3
"""Build 1:1 vector artwork and an optical proof for stair risers."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET

from artwork import read_art
from geometry import eye_from, layout, visible
from plates import build, plate_svg, read_plate, roll_pdf, tile_pdf
from proof import proof_svg
from survey import survey


def compile_job(config_path, destination, roll_only=False):
    config_path, destination = Path(config_path), Path(destination)
    config=json.loads(config_path.read_text(encoding='utf8'))
    name=config.get('name','Untitled')
    if not isinstance(name,str) or not name.strip() or len(name)>100:
        raise ValueError('name must contain 1–100 characters')
    faces=layout(config)
    eye=eye_from(config['eye_mm'],faces[0].width)
    witness=eye_from(config['check_eye_mm'],faces[0].width)
    source=config_path.parent / config['artwork']
    view,ink=read_art(source)
    plates=build(config,faces,eye,view,ink)
    if destination.exists():
        raise ValueError(f'{destination} exists; choose a new output directory')
    destination.parent.mkdir(parents=True,exist_ok=True)
    temp=Path(tempfile.mkdtemp(prefix='.riser-',dir=destination.parent))
    try:
        (temp/'risers').mkdir()
        saved=[]
        records=[]
        for plate, span in zip(plates,visible(faces,eye)):
            face=plate.face
            filename=f'risers/R{face.index:02}.svg'
            plate_svg(plate,temp/filename)
            saved.append(read_plate(temp/filename,face))
            records.append({'riser':face.index,'file':filename,'panel_mm':[face.width,face.rise],
                            'front_depth_mm':face.depth,'top_elevation_mm':face.top,
                            'visible_height_mm':round(span,6),'art_window_mm':list(saved[-1].clip),
                            'candidate_paths':len(saved[-1].inks)})
        roll_pdf(saved,temp/'roll-1to1.pdf')
        tiles=[] if roll_only else tile_pdf(saved,temp/'a4-tiles.pdf')
        proof_svg(temp/'proof.svg',name,faces,eye,witness,view,ink,saved)
        scan=survey(temp,config,faces,saved,eye,witness)
        manifest={'view_scan':'view-scan.json','standing_guide':'standing-guide.pdf',
                  'sampled_anchor_count':len(scan['anchors']),'name':name,'units':'mm','sheet_order':'R01 at the bottom; rows top down; columns left to right',
                  'eye_mm':config['eye_mm'],'witness_eye_mm':config['check_eye_mm'],
                  'frame_mm':config['frame_mm'],'risers':records,'a4_tiles':tiles}
        (temp/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
        # Refuse concurrent writes to any completed directory (rename fails
        # for an existing nonempty destination).
        os.rename(temp,destination)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    return manifest


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('flight',help='Measured flight JSON, referencing a local SVG')
    cli.add_argument('-o','--output',required=True,help='New directory for plates and proofs')
    cli.add_argument('--roll-only',action='store_true',help='Skip A4 tiling')
    args=cli.parse_args()
    try:
        manifest=compile_job(args.flight,args.output,args.roll_only)
    except (ValueError, KeyError, TypeError, OSError, ET.ParseError, IndexError,
            AssertionError, RecursionError, OverflowError) as exc:
        cli.exit(2,f'riser: {exc}\n')
    n=len(manifest['risers'])
    print(f'{n} risers | {len(manifest["a4_tiles"])} A4 sheets | {args.output}')
    if all(not rec['candidate_paths'] for rec in manifest['risers']):
        print('No visible ink. Check the art frame and sightline.',file=sys.stderr)


if __name__=='__main__':
    main()
