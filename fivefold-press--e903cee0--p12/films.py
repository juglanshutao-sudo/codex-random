"""A4 black positives of the final opaque spot inks, including knockouts."""
from pathlib import Path
from xml.etree import ElementTree as E
import json

from plates import EDITIONS, SVG, layer, node, txt


CROSSES = ((9,26),(201,26),(9,244),(201,244))


def write_films(directory: Path, plate: bytes, edition: str, palette: str):
    inks = EDITIONS[palette]
    source = E.fromstring(plate)
    pigments = {n.get(attr) for n in source.iter() for attr in ('fill','stroke')}
    entries = []
    directory.mkdir()
    for index, ink in enumerate((*inks.colors,inks.chalk,inks.key),1):
        if ink not in pigments:
            continue
        # White paint in the same stacking order knocks a previous black mark
        # out of this positive. Paths, line caps, clips and type stay vector.
        film = E.fromstring(plate)
        for n in film.iter():
            for attr in ('fill','stroke'):
                paint = n.get(attr,'')
                if paint.startswith('#'):
                    n.set(attr,'black' if paint == ink else 'white')
        film.find(f'{{{SVG}}}title').text = f'{EDITIONS[edition].title} · film {index} · {ink}'
        film.find(f'{{{SVG}}}desc').text = 'Positive film. Black exposes one named spot ink. Align all four crosses.'
        guide = layer(film,'film-guide','Alignment · mask guide marks on press')
        guide.set('fill','black')
        for x,y in CROSSES:
            node(guide,'path',d=f'M{x-2.4} {y}h4.8 M{x} {y-2.4}v4.8',stroke='black',stroke_width='.18')
            node(guide,'circle',cx=x,cy=y,r='1.05',fill='none',stroke='black',stroke_width='.18')
        txt(guide,14,289,f'{EDITIONS[edition].title}   /   FILM {index:02}   /   {ink.upper()}',2.8)
        txt(guide,196,289,'A4   •   100%',2.8,text_anchor='end')
        filename = f'{index:02}-{ink[1:]}.svg'
        (directory/filename).write_bytes(E.tostring(film,encoding='utf-8',xml_declaration=True))
        entries.append(dict(file=filename,target_rgb=ink))
    manifest=dict(edition=edition,palette=palette,page_mm=[210,297],stock_rgb=inks.paper,
                  registration_centers_mm=CROSSES,films=entries)
    (directory/'inks.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
