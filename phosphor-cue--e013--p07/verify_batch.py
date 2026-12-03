"""Count actual decoder calls and validate ZIP provenance through normal CLI parsing."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from io import StringIO, BytesIO
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
from zipfile import ZipFile

from PIL import Image

import phosphor

ROOT=Path(__file__).resolve().parent
TRACK=ROOT/'examples/night-line.cdg'
CUES=['4.5','6.9','7.1','12.5','15.3','00:04.500']


def observe(*args, code=0):
    applied=0
    original=phosphor.Graphics.apply
    def counted(state,packet):
        nonlocal applied
        applied+=1
        return original(state,packet)
    errors=StringIO()
    with patch.object(phosphor.Graphics,'apply',counted), patch.object(sys,'argv',['phosphor.py',*map(str,args)]):
        with redirect_stderr(errors),redirect_stdout(StringIO()):
            status=phosphor.main()
    assert status==code,(status,errors.getvalue(),args)
    return applied


def main():
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        work=Path(folder)
        single=work/'single.png'
        old=[]
        for cue in CUES:
            applied=observe('frame',TRACK,'--at',cue,'-o',single)
            old.append(dict(cue=cue,packet=applied-1,applied=applied,png_sha256=sha256(single.read_bytes()).hexdigest()))
        result=work/'frames.zip'
        actual=observe('batch',TRACK,'--at',*CUES,'-o',result)
        with ZipFile(result) as archive:
            assert archive.testzip() is None
            manifest=json.loads(archive.read('manifest.json'))
            assert manifest['decoded_packets']==actual==4591
            assert manifest['decoded_prefix_sha256']==sha256(TRACK.read_bytes()[:actual*24]).hexdigest()
            assert [r['requested'] for r in manifest['requests']]==CUES
            for r in manifest['frames']:
                entry=archive.read(r['path'])
                assert sha256(entry).hexdigest()==r['png_sha256']
                assert all(i['png_sha256']==r['png_sha256'] for i in old if i['packet']==r['packet'])
                with Image.open(BytesIO(entry)) as frame:
                    assert frame.mode=='P' and frame.size==(288,192)
            assert len(manifest['frames'])==5
            with Image.open(BytesIO(archive.read('sheets/001.png'))) as sheet:
                assert sheet.size==(936,480)
                # The first four frames are opaque. Read the contact-sheet crops
                # independently of local font rendering and thumbnail labels.
                for i,meta in enumerate(manifest['frames'][:4]):
                    with Image.open(BytesIO(archive.read(meta['path']))) as png:
                        x,y=(i%3)*312+12,(i//3)*240+12
                        assert sheet.crop((x,y,x+288,y+192)).tobytes()==png.convert('RGBA').convert('RGB').tobytes()
            assert archive.read('manifest.json')==(ROOT/'evidence/v3/manifest.json').read_bytes()
        with ZipFile(ROOT/'evidence/v3/night-line-cues.zip') as supplied:
            assert supplied.testzip() is None
            assert supplied.read('sheets/001.png')==(ROOT/'evidence/v3/contacts.png').read_bytes()
            assert supplied.read('manifest.json')==(ROOT/'evidence/v3/manifest.json').read_bytes()
        second=work/'second.zip'
        observe('batch',TRACK,'--at',*CUES,'-o',second)
        assert result.read_bytes()==second.read_bytes()
        # Out-of-order cues, ten unique frames (two sheets) and a duplicate at the EOF.
        pages=work/'pages.zip'
        times=['16','8','7','6','5','4','3','2','1','0','4799/300']
        assert observe('batch',TRACK,'--at',*times,'--view','tv','-o',pages)==4800
        with ZipFile(pages) as archive:
            m=json.loads(archive.read('manifest.json'))
            assert m['sheets']==2 and len(m['frames'])==10
            assert [f['packet'] for f in m['frames']]==[0,300,600,900,1200,1500,1800,2100,2400,4799]
            assert m['requests'][0]['packet']==m['requests'][-1]['packet']==4799
            assert m['frames'][-1]['sheet']=='sheets/002.png' and m['frames'][-1]['cell']==1
            with Image.open(BytesIO(archive.read(m['frames'][0]['path']))) as tv:
                assert tv.size==(300,216)
        # Warnings survive in the manifest only after the offending packets.
        diag=ROOT/'examples/diagnostic.cdg'
        observe('batch',diag,'--at','0','5/300','-o',pages,code=1)
        with ZipFile(pages) as archive:
            m=json.loads(archive.read('manifest.json'))
            assert [f['warnings_before_or_at'] for f in m['frames']]==[0,3]
        original=pages.read_bytes()
        assert observe('batch',TRACK,'--at','0','17','-o',pages,code=2)==0
        assert pages.read_bytes()==original
        # Exercise write rollback after the first PNG has already reached staging.
        with patch('contact.ContactArchive.flush_page',side_effect=OSError('injected full-disk error')):
            observe('batch',TRACK,'--at','0','-o',pages,code=2)
        assert pages.read_bytes()==original
        separate=sum(row['applied'] for row in old)
        distinct=sum(dict((row['packet'],row['applied']) for row in old).values())
        print(json.dumps(dict(single_runs=old,individual_packet_applications=separate,
                    unique_individual_packet_applications=distinct,batch_packet_applications=actual,
                    batch_unique_frames=5,batch_requests=6,saved_vs_unique_percent=round((1-actual/distinct)*100,2),
                    saved_vs_all_percent=round((1-actual/separate)*100,2),
                    verified=['indexed PNG bytes','prefix SHA-256','contact sheet readback',
                     'request order and duplicates','multi-page TV view and EOF','warning prefix',
                     'invalid cue preserves previous output','partial archive write rollback']),indent=2))

if __name__=='__main__':
    main()
