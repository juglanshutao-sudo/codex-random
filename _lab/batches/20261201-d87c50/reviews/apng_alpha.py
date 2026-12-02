"""Independent 1-bit transparency witness. Run with the project on PYTHONPATH."""
from pathlib import Path
from tempfile import TemporaryDirectory
import struct, zlib
from PIL import Image
import reliquary
def chunk(kind, data):
 return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))
for key in [0,1]:
 data=b"\x89PNG\r\n\x1a\n"+b"".join(chunk(kind,body) for kind,body in [
   (b'IHDR',struct.pack('>2I5B',2,1,1,0,0,0,0)),(b'tRNS',struct.pack('>H',key)),(b'acTL',struct.pack('>II',1,1)),
   (b'fcTL',struct.pack('>5I2H2B',0,2,1,0,0,1,100,0,0)),(b'IDAT',zlib.compress(bytes([0,64]))),(b'IEND',b'')])
 with TemporaryDirectory() as tmp:
  path=Path(tmp)/'input.png';path.write_bytes(data);out=Path(tmp)/'out'
  reliquary.export(path,out)
  with Image.open(out/'frame-00001.png') as im:
   got=[im.getpixel((x,0))[1] for x in range(2)]
  print(key,'alpha',got,'expected',[0 if x==key else 255 for x in range(2)])
