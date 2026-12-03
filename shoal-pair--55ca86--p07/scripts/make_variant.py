"""Make a declared derivative: remove exactly one uncertainty from one native supergrid."""
import argparse
import json
import shutil
from pathlib import Path

import h5py

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("original",type=Path)
parser.add_argument("output",type=Path)
args=parser.parse_args()
if args.output.exists():
    parser.error("output already exists")
# Fixed coordinates were selected in the *original* real VR tile using GDAL.
with h5py.File(args.original) as src:
    g=src["BAG_root"]
    cell=g["varres_metadata"][2,3]
    index=int(cell["index"])+8*int(cell["dimensions_x"])+22
    record=g["varres_refinements"][0,index]
    if abs(float(record["depth"])+349.5903015136719)>1e-5 or abs(float(record["depth_uncrt"])-25.67462158203125)>1e-5:
        parser.error("source does not match designated D00158 original record")
shutil.copyfile(args.original,args.output)
with h5py.File(args.output,"r+") as dst:
    data=dst["BAG_root/varres_refinements"]
    record=data[0,index]
    before=float(record["depth_uncrt"])
    record["depth_uncrt"]=data.fillvalue["depth_uncrt"]
    data[0,index]=record
print(json.dumps(dict(layer="fine-2-3",row=8,col=22,packed_index=index,
                      elevation=float(record["depth"]),before=before,after=float(record["depth_uncrt"]),
                      kind="missing_uncertainty",gdal_pixel=22,gdal_line=31)))
