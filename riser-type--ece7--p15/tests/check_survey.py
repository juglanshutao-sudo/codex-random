"""Independently locate the released survey samples on the physical PDF pages."""
import json
import math
import sys
from pathlib import Path
import pymupdf


def verify(directory):
    scan=json.loads((directory/'view-scan.json').read_text())
    job=json.loads((directory/'manifest.json').read_text())
    pixels_per_mm=16
    scale=pymupdf.Matrix(pixels_per_mm*25.4/72,pixels_per_mm*25.4/72)
    checked=0
    largest_color_difference=0
    shifts=[]
    with pymupdf.open(directory/'roll-1to1.pdf') as pdf:
        for record,page in zip(job['risers'],pdf):
            for anchor in scan['anchors']:
                if record['riser']!=anchor['riser']:
                    continue
                x,y=anchor['local_mm']
                expected=bytes.fromhex(anchor['ink'][1:])
                pt=72/25.4
                patch=pymupdf.Rect((x-.5)*pt,(y-.5)*pt,(x+.5)*pt,(y+.5)*pt)
                pix=page.get_pixmap(matrix=scale,clip=patch)
                rgb=pix.pixel(int(pixels_per_mm*x)-pix.x,int(pixels_per_mm*y)-pix.y)
                largest_color_difference=max(largest_color_difference,max(abs(a-b) for a,b in zip(expected,rgb)))
                z=record['top_elevation_mm']-y
                depth=record['front_depth_mm']
                def ray(eye):
                    ex,dist,ez=eye
                    # Plane intersection with the line through the wall sample
                    # and observer, expressed as a weighted combination.
                    return ((depth*ex+dist*x)/(dist+depth), -(depth*ez+dist*z)/(dist+depth))
                shifts.append(math.dist(ray(job['eye_mm']),ray(job['witness_eye_mm'])))
                checked+=1
    if not shifts:
        raise ValueError('example has no ink anchors')
    # This sample's witness sees every sampled point. Check visibility first
    # before interpreting the aggregate of all offsets.
    assert scan['witness']['hidden']==0
    assert checked==len(scan['anchors']) and largest_color_difference<=5
    maximum=max(shifts)
    rms=math.sqrt(sum(v*v for v in shifts)/checked)
    assert abs(rms-scan['witness']['rms_mm'])<.00001 and abs(maximum-scan['witness']['max_mm'])<.00001
    with pymupdf.open(directory/'standing-guide.pdf') as pdf:
        sheet=pdf[0].get_text()
        assert len(pdf)==1 and f'{maximum:.2f}' in sheet
        for axis in scan['single_axis'].values():
            lo,hi=axis['connected_passing_sample_offsets_mm']
            assert f'{lo:+g} to {hi:+g} mm' in sheet
    print(json.dumps({'pdf_ink_anchors':checked,'raster_pixels_per_mm':pixels_per_mm,
                      'max_channel_difference':largest_color_difference,'witness_pdf_anchor_max_mm':maximum,
                      'witness_pdf_anchor_rms_mm':rms,'floor_sample_count':scan['floor_samples'],
                      'floor_pass_count':scan['floor_passing'],'axis_offsets_mm':{
                          k:a['connected_passing_sample_offsets_mm'] for k,a in scan['single_axis'].items()}},indent=2))


if __name__=='__main__':
    verify(Path(sys.argv[1]))
