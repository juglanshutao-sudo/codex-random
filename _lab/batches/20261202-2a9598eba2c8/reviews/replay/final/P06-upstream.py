from urllib.request import urlopen
from pathlib import Path
import hashlib,re
lines=Path('examples/firefox/ORIGIN.md').read_text()
for file,url,ranges,sha in re.findall(r'\[([^\]]+\.ftl)\]\((https://raw\.githubusercontent\.com/[^)]+)\)，行 ([0-9–, ]+) \| `([a-f0-9]{64})`',lines):
 raw=urlopen(url,timeout=15).read()
 assert hashlib.sha256(raw).hexdigest()==sha
 source=raw.decode().splitlines()
 candidate=(Path('examples/firefox')/file).read_text().splitlines()
 for raw_range in ranges.split(','):
  a,b=map(int,raw_range.strip().split('–'))
  block='\n'.join(source[a-1:b])
  assert block in '\n'.join(candidate),file
 print(file,sha,ranges,'match')
