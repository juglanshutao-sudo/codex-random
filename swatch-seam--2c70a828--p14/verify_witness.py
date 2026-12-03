"""Regression for subpixel sample rectangles and interrupted PNG publication."""
from pathlib import Path
import json
import tempfile
from unittest.mock import patch
import numpy as np
from PIL import Image
from verify import run
from swatch import publish_png


def verify_witness():
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        y,x=np.indices((1000,1000))
        src=np.stack((x%256,y%256,((x//9+y//7)%2)*179+32),axis=-1).astype('uint8')
        sample,edition,target=folder/'source.png',folder/'edition',folder/'witness.png'
        Image.fromarray(src).save(sample)
        run('make',sample,edition,'--width',8,'--height',8,'--block',2,'--overlap',1,'--seed',4)
        traced=json.loads(run('trace',edition,0,0,'--png',target))
        with Image.open(target) as png:
            png.verify()
        before=target.read_bytes()
        run('trace',edition,7,7,'--png',target,ok=False)
        assert target.read_bytes()==before
        target.unlink()

        def failed_encode(self, path, **kwargs):
            path.write_bytes(b'partial')
            raise OSError('interrupted during encode')

        with patch.object(Image.Image,'save',failed_encode):
            try:
                publish_png(Image.new('RGB',(20,20)),target)
            except OSError as exc:
                assert str(exc)=='interrupted during encode'
            else:
                raise AssertionError('injected export failure ignored')
        assert not target.exists() and not list(folder.glob('.witness-*'))
        run('trace',edition,7,7,'--png',target)
        return {'source_size':[1000,1000],'block':2,'canvas':[8,8],
                'trace':traced,'png_bytes':len(before),'occupied_preserved':True,
                'interrupted_export_left_files':0,'same_path_retry':True}


if __name__=='__main__':
    print(json.dumps(verify_witness(),indent=2))
