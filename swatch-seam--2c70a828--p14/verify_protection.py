"""Run the motif-preserving workflow with locked source placements and repeatable evidence."""
from pathlib import Path
import json
import shutil
import tempfile
import numpy as np
from PIL import Image
from verify import run, ROOT


def check_edges(directory,mask):
    with np.load(directory/'provenance.npz') as m:
        owners=m['block_id']
        sx,sy=m['source_x'],m['source_y']
        src=np.array(Image.open(directory/'source.png'))
        assert np.array_equal(src[sy,sx],np.array(Image.open(directory/'texture.png')))
        motif=mask[sy,sx]>0
        rows=(owners[1:,:]!=owners[:-1,:])
        cols=(owners[:,1:]!=owners[:,:-1])
        return {'all_edges':int(rows.sum()+cols.sum()),
                'touching_painted':int((rows&(motif[1:,:]|motif[:-1,:])).sum()+
                                       (cols&(motif[:,1:]|motif[:,:-1])).sum())}


def ledger(folder):
    return json.loads((folder/'edition.json').read_text())


def exercise():
    with tempfile.TemporaryDirectory() as temp:
        folder=Path(temp)
        first, second=folder/'first',folder/'second'
        sample=ROOT/'samples'/'orchard.png'
        maskfile=ROOT/'samples'/'orchard-mask.png'
        mask=np.array(Image.open(maskfile))
        run('make',sample,first,'--title','Night Orchard','--width',384,'--height',246,
            '--block',60,'--overlap',17,'--seed',240,'--candidates',104)
        run('protect',first,maskfile,second,'--strength',2)
        base,guard=ledger(first),ledger(second)
        assert base['placements']==guard['placements']
        assert guard['hashes']==ledger(ROOT/'demo'/'night-orchard')['hashes']
        assert guard['metrics']['protection']=={'unguided':check_edges(first,mask),'guided':check_edges(second,mask)}
        noink=folder/'clear.png'
        Image.new('L',(192,192),0).save(noink)
        run('protect',first,noink,folder/'unchanged')
        assert ledger(folder/'unchanged')['hashes']==base['hashes']
        minimal=folder/'moved'
        minimal.mkdir()
        for filename in ('source.png','edition.json','mask.png'):
            shutil.copy(second/filename,minimal/filename)
        run('replay',minimal,folder/'reopened')
        assert ledger(folder/'reopened')==guard
        run('vary',minimal,folder/'variant','--seed',375,'--width',160)
        variant=ledger(folder/'variant')
        assert variant['guide']==guard['guide'] and variant['parameters']['width']==160
        assert variant['hashes']['texture']!=guard['hashes']['texture']
        result=json.loads(run('trace',second,243,40,'--png',folder/'trace.png'))
        shutil.copy(noink,minimal/'mask.png')
        changed=run('replay',minimal,folder/'invalid',ok=False)
        Image.new('L',(191,192),255).save(noink)
        wrong=run('protect',first,noink,folder/'invalid',ok=False)
        invalid=run('protect',first,maskfile,folder/'invalid','--strength',0,ok=False)
        assert not (folder/'invalid').exists()
        return {'verified_pixels_per_edition':384*246,'frozen_placements':len(base['placements']),
                'same_blocks':True,'white_stencil_pixels':int((mask>0).sum()),
                'edges':guard['metrics']['protection'],'unguided_mean_jump':base['metrics']['dynamic']['mean_abs_channel_jump'],
                'protected_mean_jump':guard['metrics']['dynamic']['mean_abs_channel_jump'],
                'zero_mask_exact':True,'three_file_replay_exact':True,'variant_retains_guide':True,
                'trace':result,'errors':[changed,wrong,invalid]}


if __name__=='__main__':
    print(json.dumps(exercise(),indent=2))
