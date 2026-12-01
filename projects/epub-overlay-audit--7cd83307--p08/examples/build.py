"""Build deterministic two-chapter EPUBs using the included spoken cue track."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

HERE = Path(__file__).resolve().parent
XHTML = 'http://www.w3.org/1999/xhtml'


def doc(inner):
    return f'<html xmlns="{XHTML}" xmlns:epub="http://www.idpf.org/2007/ops" lang="en"><head><title>River watch</title></head><body>{inner}</body></html>'


def cue(target, start='0', end='3s', audio=True):
    clip = (f'<audio src="../sound/river.mp3" clipBegin="{start}"' +
            (f' clipEnd="{end}"' if end is not None else '') + '/>') if audio else ''
    return f'<par><text src="../text/{target}"/>{clip}</par>'


def overlay(docname, cues):
    return (f'<smil xmlns="http://www.w3.org/ns/SMIL" xmlns:epub="http://www.idpf.org/2007/ops" version="3.0">'
            f'<body><seq epub:textref="../text/{docname}">{"".join(cues)}</seq></body></smil>')


def members(broken=False):
    package = '''<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="uid" version="3.0">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>River watch</dc:title><dc:identifier id="uid">urn:example:river-watch</dc:identifier><dc:language>en</dc:language>
<meta property="dcterms:modified">2026-12-01T00:00:00Z</meta><meta property="media:duration">9s</meta><meta property="media:duration" refines="#m1">6s</meta><meta property="media:duration" refines="#m2">3s</meta></metadata>
<manifest><item id="a" href="text/river%20watch.xhtml" media-type="application/xhtml+xml" media-overlay="m1"/>
<item id="b" href="text/bridge.xhtml" media-type="application/xhtml+xml" media-overlay="m2"/>
<item id="m1" href="timing/one.smil" media-type="application/smil+xml"/><item id="m2" href="timing/two.smil" media-type="application/smil+xml"/>
<item id="voice" href="sound/river.mp3" media-type="audio/mpeg"/><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/></manifest>
<spine><itemref idref="a"/><itemref idref="b"/></spine></package>'''
    first = 'river%20watch.xhtml'
    good = [cue(first + '#title'), cue(first + '#river', '3000ms', '00:00:06')]
    bad = [cue(first + '#river'), cue(first + '#title', '2s', '4s'),
           cue(first + '#word', '5s', '4s'), cue(first + '#removed', '4s', None)]
    return {'mimetype': 'application/epub+zip',
            'META-INF/container.xml': '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="EPUB/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>',
            'EPUB/book.opf': package,
            'EPUB/nav.xhtml': doc('<nav epub:type="toc"><h1>Contents</h1><ol><li><a href="text/river%20watch.xhtml">River</a></li><li><a href="text/bridge.xhtml">Bridge</a></li></ol></nav>'),
            'EPUB/text/river watch.xhtml': doc('<h1 id="title">River watch.</h1><p id="river">The river <em id="word">rose</em> at dawn.</p><span hidden="">Typesetter note.</span>' + ('<p>Unmarked bank.</p>' if broken else '')),
            'EPUB/text/bridge.xhtml': doc('<p id="bridge">We marked the bridge.</p>'),
            'EPUB/timing/one.smil': overlay(first, bad if broken else good),
            'EPUB/timing/two.smil': overlay('bridge.xhtml', [cue('bridge.xhtml#bridge', '00:06', '0:00:09')]),
            'EPUB/sound/river.mp3': (HERE/'river.mp3').read_bytes()}


def write(path, files):
    with ZipFile(path, 'w') as book:
        for name, data in files.items():
            member = ZipInfo(name, date_time=(2026, 12, 1, 0, 0, 0))
            member.compress_type = ZIP_STORED if name == 'mimetype' or name.endswith('.mp3') else ZIP_DEFLATED
            book.writestr(member, data)


if __name__ == '__main__':
    write(HERE/'river.epub', members())
    write(HERE/'river-broken.epub', members(True))
