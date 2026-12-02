"""Stream TMX units and extract plain, searchable bilingual evidence."""
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass, field

LANG = '{http://www.w3.org/XML/1998/namespace}lang'
CODE = {'bpt', 'ept', 'it', 'ph', 'ut'}


def local(name):
    return name.rpartition('}')[2]


def children(node, name):
    return (child for child in node if local(child.tag) == name)


def visible(node):
    """The main flow excludes native codes. Keep subflows addressable separately."""
    parts = [node.text or '']
    for child in node:
        tag = local(child.tag)
        if tag not in CODE and tag != 'sub':
            parts.append(visible(child))
        elif tag == 'ph':
            # Object boundary. Text on either side must not become a single word.
            parts.append(' ')
        parts.append(child.tail or '')
    return ''.join(parts)


def props(node):
    result = []
    for prop in children(node, 'prop'):
        item = {'type': prop.get('type', ''), 'value': ''.join(prop.itertext())}
        lang = prop.get(LANG, prop.get('lang'))
        if lang is not None:
            item['lang'] = lang
        if 'o-encoding' in prop.attrib:
            item['o-encoding'] = prop.get('o-encoding')
        result.append(item)
    return result


@dataclass
class Inventory:
    units: int = 0
    pairs: int = 0
    skipped: int = 0
    languages: Counter = field(default_factory=Counter)
    header_source: str = ''


def variants(unit, stats):
    for index, item in enumerate(children(unit, 'tuv'), 1):
        lang = item.get(LANG) or item.get('lang') or ''
        stats.languages[lang or '(missing)'] += 1
        seg = next(children(item, 'seg'), None)
        if not lang or seg is None:
            continue
        text = visible(seg).strip()
        subflows = [visible(n) for n in seg.iter() if local(n.tag) == 'sub']
        if text or any(value.strip() for value in subflows):
            yield {'index': index, 'lang': lang, 'text': text,
                   'subflows': subflows,
                   'props': props(item)}


def read_pairs(path, source, target, stats):
    """Yield all same-TU variant pairs, retaining at most the current TU tree."""
    parents = []
    saw_body = False
    with path.open('rb') as stream:
        for event, node in ET.iterparse(stream, events=('start', 'end')):
            tag = local(node.tag)
            if event == 'start':
                if not parents and tag != 'tmx':
                    raise ValueError('expected a TMX root element')
                parents.append(node)
                if len(parents) == 2:
                    if tag == 'header':
                        stats.header_source = node.get('srclang', '')
                    elif tag == 'body':
                        if saw_body:
                            raise ValueError('multiple TMX body elements')
                        saw_body = True
                continue
            if len(parents) == 3 and tag == 'tu' and local(parents[-2].tag) == 'body':
                stats.units += 1
                items = list(variants(node, stats))
                sources = [item for item in items if item['lang'].casefold() == source]
                targets = [item for item in items if item['lang'].casefold() == target]
                if not sources or not targets:
                    stats.skipped += 1
                metadata = props(node)
                for src in sources:
                    for dst in targets:
                        stats.pairs += 1
                        yield {'file': str(path), 'unit': stats.units, 'tuid': node.get('tuid'),
                               'source': src, 'target': dst, 'props': metadata}
                parents[-2].remove(node)
            parents.pop()
    if not saw_body:
        raise ValueError('missing TMX body')
