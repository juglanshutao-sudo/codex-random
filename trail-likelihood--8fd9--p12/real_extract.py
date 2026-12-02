"""Rebuild a public vehicle-survey excerpt from the CC BY 4.0 archive."""
import argparse
import csv
import hashlib
import io
import math
import zipfile
from pathlib import Path
from trail import Network, write

ARCHIVE_SHA = 'b7b8a2d878026605d59aa87fbdb88f77e3650b102d59e43fbba8575d583df91e'
URL = 'https://raw.githubusercontent.com/amazon-science/precision-gnss/264270abf9d48fb38068e250f504bed9abd48f40/trajectories.zip'


def extract(path):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=ARCHIVE_SHA:
        raise ValueError('source archive checksum mismatch')
    with zipfile.ZipFile(path) as archive:
        def rows(k,instrument):
            name = f'trajectories/trajectory_0{k}/{instrument}_gnss.csv'
            with archive.open(name) as src:
                return [(row['GPS Week'],row['GPS TOW [s]'],float(row['Lat [deg]']),float(row['Lon [deg]']))
                        for row in csv.DictReader(io.TextIOWrapper(src))]
        survey = rows(1,'reference')
        lat,lon = survey[40000][2:]
        def local(row):
            return [round(6371008.8*math.radians(row[3]-lon)*math.cos(math.radians(lat)),3),
                    round(6371008.8*math.radians(row[2]-lat),3)]
        spec = {'nodes':{f'p{i}':local(survey[j]) for i,j in enumerate(range(39760,40241,40))},
                'edges':{f's{i:02}':[f'p{i}',f'p{i+1}'] for i in range(12)}}
        net = Network(spec)
        traces = []
        for k in (2,3,4):
            ref,low = rows(k,'reference'),rows(k,'precision')
            mid = min(range(0,len(ref),10), key=lambda j:math.hypot(*local(ref[j])))
            points=[]
            for j in range(mid-120,mid+121,5):
                if ref[j][:2]!=low[j][:2]:
                    raise ValueError('instruments not synchronized')
                truth = local(ref[j])
                candidates = net.project_all(dict(zip(('x','y'),truth)))
                label = min(candidates,key=lambda e:candidates[e].error)
                x,y=local(low[j])
                points.append({'x':x,'y':y,'label':label,'reference_xy_m':truth})
            traces.append({'id':f'public-drive-0{k}','split':'train' if k==2 else 'test',
                           'source':f'precision-gnss trajectory_0{k}','points':points})
    return {'format':1,'units':'m','source':{'kind':'public experimental vehicle survey',
            'archive_sha256':ARCHIVE_SHA,'license':'CC BY 4.0','url':URL,
            'labels':'nearest segment to a separate synchronized reference receiver; proxy only'},
            'network':spec,'traces':traces,'edits':[]}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive'); parser.add_argument('out')
    args=parser.parse_args()
    write(args.out,extract(args.archive))
