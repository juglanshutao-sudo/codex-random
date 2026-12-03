"""Run with MSGFMT=/path/to/msgfmt if GNU gettext is outside PATH."""
import gettext
import json
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    mo = Path(tmp, 'catalog.mo')
    tool = os.getenv('MSGFMT', 'msgfmt')
    subprocess.run([tool, '-o', mo, root / 'singular.po'], check=True)
    with mo.open('rb') as fp:
        catalog = gettext.GNUTranslations(fp)
    result = {
        'compiler': subprocess.check_output([tool, '--version'], text=True).splitlines()[0],
        'accepted': catalog.pgettext('button', 'Retry'),
        'fuzzy': catalog.pgettext('menu', 'Retry'),
        'partial_last_blank': [catalog.ngettext('file', 'files', n) for n in (1, 2)],
        'partial_first_blank': [catalog.ngettext('page', 'pages', n) for n in (1, 2)],
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    assert result['accepted'] == 'Réessayer' and result['fuzzy'] == 'Retry'
