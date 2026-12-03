"""Read the delivered ZIP and execute the small QTI expression set used here.

Intentionally independent of the writer. This is a reader for the Press profile,
not a general QTI player. Unknown processing fails closed.
"""
import csv
import re
from decimal import Decimal
from itertools import combinations
from pathlib import PurePosixPath
from xml.etree import ElementTree as ET
from zipfile import ZipFile

Q = '{http://www.imsglobal.org/xsd/imsqtiasi_v3p0}'
P = '{http://www.imsglobal.org/xsd/qti/qtiv3p0/imscp_v1p1}'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exactly(parent, tag):
    children = parent.findall(tag)
    require(len(children) == 1, f'expected one {tag}')
    return children[0]


def content(element):
    result = element.text or ''
    for child in element:
        require(child.tag == Q + 'br', 'unsupported rich text in package')
        result += '\n' + (child.tail or '')
    return result


def read_package(path):
    with ZipFile(path) as z:
        names = z.namelist()
        require(len(set(names)) == len(names), 'duplicate ZIP member')
        manifest = ET.fromstring(z.read('imsmanifest.xml'))
        require(manifest.tag == P + 'manifest', 'wrong QTI manifest namespace')
        resources = exactly(manifest, P + 'resources')
        items = []
        seen = set()
        hrefs = set()
        for resource in resources:
            require(resource.tag == P + 'resource' and resource.get('type') == 'imsqti_item_xmlv3p0',
                    'unexpected resource type')
            key, href = resource.attrib['identifier'], resource.attrib['href']
            require(href not in hrefs and key not in seen, 'duplicate resource or identifier')
            hrefs.add(href)
            seen.add(key)
            require(not PurePosixPath(href).is_absolute() and '..' not in PurePosixPath(href).parts,
                    'manifest item path must be relative')
            require(exactly(resource, P + 'file').get('href') == href, 'file does not match item href')
            root = ET.fromstring(z.read(href))
            require(root.tag == Q + 'qti-assessment-item' and root.get('identifier') == key,
                    'item identifier or namespace mismatch')
            items.append((href, Item(root)))
        require(set(names) == hrefs | {'imsmanifest.xml'}, 'unreferenced members in package')
        return items


class Item:
    def __init__(self, root):
        self.key = root.attrib['identifier']
        self.title = root.attrib['title']
        decl = exactly(root, Q + 'qti-response-declaration')
        self.response = decl.attrib['identifier']
        self.cardinality = decl.attrib['cardinality']
        require(decl.get('base-type') == 'identifier', 'non-identifier response')
        self.correct = [v.text for v in exactly(decl, Q+'qti-correct-response').findall(Q+'qti-value')]
        self.mapping = exactly(decl, Q+'qti-mapping')
        self.entries = {e.attrib['map-key']: Decimal(e.attrib['mapped-value']) for e in self.mapping}
        require(len(self.entries) == len(self.mapping), 'duplicate map key')
        interaction = exactly(exactly(root, Q+'qti-item-body'), Q+'qti-choice-interaction')
        require(interaction.get('response-identifier') == self.response, 'unbound interaction')
        self.prompt = content(exactly(interaction, Q+'qti-prompt'))
        choices = interaction.findall(Q+'qti-simple-choice')
        self.labels = {c.attrib['identifier']: content(c) for c in choices}
        require(len(choices) == len(self.labels) and self.entries.keys() == self.labels.keys(),
                'ambiguous choices or missing map entries')
        def bound(name, default):
            raw = interaction.get(name, default).strip()
            require(re.fullmatch(r'[+-]?[0-9]+', raw) and int(raw) >= 0,
                    f'{self.key}: {name} must be a nonnegative integer')
            return int(raw)

        self.minimum = bound('min-choices', '0')
        maximum = bound('max-choices', '1')
        self.maximum = len(choices) if maximum == 0 else maximum
        require(self.minimum <= self.maximum <= len(choices),
                f'{self.key}: infeasible choice bounds {self.minimum}..{self.maximum} '
                f'for {len(choices)} options')
        require(self.cardinality in {'single', 'multiple'},
                f'{self.key}: unsupported response cardinality {self.cardinality}')
        require(self.cardinality != 'single' or self.maximum == 1,
                f'{self.key}: a single response cannot store up to {self.maximum} selections')
        self.process = exactly(root, Q+'qti-response-processing')
        self.outcomes = {d.attrib['identifier']: d for d in root.findall(Q+'qti-outcome-declaration')}
        self.messages = [(f.attrib['outcome-identifier'], f.attrib['identifier'],
                          content(exactly(f, Q+'qti-content-body'))) for f in root.findall(Q+'qti-modal-feedback')]
        require(all(f.get('show-hide') == 'show' for f in root.findall(Q+'qti-modal-feedback')),
                'unsupported visibility rule')

    def evaluate(self, selection):
        require(self.minimum <= len(selection) <= self.maximum and
                len(selection) == len(set(selection)) and all(k in self.labels for k in selection),
                f'{self.key}: illegal response {selection}')
        values = {self.response: (tuple(selection) if selection else None)}
        for name, declaration in self.outcomes.items():
            default = declaration.find(Q+'qti-default-value/'+Q+'qti-value')
            values[name] = Decimal(default.text) if default is not None else None

        def expr(x):
            if x.tag == Q+'qti-variable':
                return values[x.attrib['identifier']]
            if x.tag == Q+'qti-is-null':
                return expr(x[0]) is None
            if x.tag == Q+'qti-base-value':
                return Decimal(x.text) if x.get('base-type') == 'float' else (x.text,)
            if x.tag == Q+'qti-map-response':
                selected = values[x.attrib['identifier']]
                if selected is None:
                    return None
                value = sum(self.entries.get(k, Decimal(self.mapping.attrib['default-value'])) for k in set(selected))
                return min(Decimal(self.mapping.attrib['upper-bound']),
                           max(Decimal(self.mapping.attrib['lower-bound']), value))
            raise ValueError('unknown scoring expression ' + x.tag)

        def execute(rule):
            if rule.tag == Q+'qti-response-condition':
                cond = exactly(rule, Q+'qti-response-if')
                otherwise = exactly(rule, Q+'qti-response-else')
                for step in (cond[1:] if expr(cond[0]) else otherwise):
                    execute(step)
            elif rule.tag == Q+'qti-set-outcome-value':
                name = rule.attrib['identifier']
                require(name in self.outcomes, 'unknown outcome ' + name)
                values[name] = expr(rule[0])
            else:
                raise ValueError('unknown processing rule ' + rule.tag)

        for rule in self.process:
            execute(rule)
        visible = [msg for outcome, token, msg in self.messages if token in (values[outcome] or ())]
        return values['SCORE'], visible


HEADERS = ['source_line','item_id','title','type','item_file','choice_id','choice_text',
           'source_fraction','qti_fraction','correct_response_member','selected_feedback','general_feedback']
RESPONSE_HEADERS = ['source_line','item_id','selection','source_score','package_score','visible_feedback']


def audit(questions, path, stream, *, responses=False):
    items = read_package(path)
    require(len(questions) == len(items), 'bank and package item counts differ')
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(RESPONSE_HEADERS if responses else HEADERS)
    total = 0
    for question, (href, item) in zip(questions, items):
        multi = question.kind == 'multiple'
        card = 'multiple' if multi else 'single'
        keys = list(item.labels)
        require((question.title, question.prompt, card, [c.label for c in question.choices]) ==
                (item.title, item.prompt, item.cardinality, list(item.labels.values())),
                f'{item.key}: title, prompt, choices or cardinality mismatch')
        source_maximum = len(keys) if multi else 1
        require((item.minimum, item.maximum) == (0, source_maximum),
                f'{item.key}: package allows {item.minimum}..{item.maximum} selections; '
                f'source allows 0..{source_maximum}')
        correct = [k for k,c in zip(keys, question.choices) if c.score == 1 or (multi and c.score > 0)]
        require(item.correct == correct, f'{item.key}: correct response mismatch')
        for ordinal, (key, c) in enumerate(zip(keys, question.choices), 1):
            require(c.score == item.entries[key], f'{item.key} option {ordinal}: mapping mismatch')
            if not responses:
                writer.writerow([question.line, item.key, question.title, question.kind, href, key, c.label,
                                 c.score, item.entries[key], key in correct, c.feedback, question.feedback])
        options = dict(zip(keys, question.choices))
        for count in range(item.minimum, item.maximum + 1):
            for selection in combinations(keys, count):
                expected = sum((options[k].score for k in selection), Decimal(0))
                if multi:
                    expected = min(Decimal(1), max(Decimal(0), expected))
                score, shown = item.evaluate(selection)
                feedback = [options[k].feedback for k in selection if options[k].feedback]
                if selection and question.feedback:
                    feedback.append(question.feedback)
                require(expected == score and feedback == shown,
                        f'{item.key}, response {selection}: expected {(expected, feedback)}, got {(score, shown)}')
                if responses:
                    writer.writerow([question.line, item.key, ' '.join(selection), expected, score, '\n'.join(shown)])
                total += 1
    return total
