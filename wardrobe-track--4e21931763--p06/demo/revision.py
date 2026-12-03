"""Create Dress 03 at a caller-selected path, closing the Port → Starboard shortcut."""
import json
from pathlib import Path
import sys

if __name__ == '__main__':
    base = Path(__file__).with_name('venue.json')
    target = Path(sys.argv[1])
    if target.resolve() == base.resolve():
        raise SystemExit('Choose a different path from venue.json')
    venue = json.loads(base.read_text(encoding='utf-8'))
    venue['revision'] = 'Dress 03 · passage closed'
    venue['links'] = [edge for edge in venue['links'] if edge[:2] != ['Port wing','Starboard wing']]
    target.write_text(json.dumps(venue,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
