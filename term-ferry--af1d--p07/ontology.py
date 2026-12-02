"""Read OBO identity metadata and explain explicit migration routes."""
from dataclasses import dataclass, field


class InputError(ValueError):
    """An input cannot be interpreted unambiguously."""


@dataclass(frozen=True)
class Reference:
    target: str
    line: int


@dataclass
class Term:
    line: int
    identifier: str = ""
    name: str = ""
    namespace: str = ""
    obsolete: bool = False
    aliases: list = field(default_factory=list)
    replacements: list = field(default_factory=list)
    suggestions: list = field(default_factory=list)


def logical_lines(stream):
    """Join escaped newlines and remove comments outside quoted values."""
    parts = []
    quoted = False
    start = 1
    for number, raw in enumerate(stream, 1):
        line = raw.rstrip('\r\n')
        if not parts:
            start = number
        escaped = False
        for index, char in enumerate(line):
            if escaped:
                escaped = False
            elif char == '\\':
                escaped = True
            elif char == '"':
                quoted = not quoted
            elif char == '!' and not quoted:
                line = line[:index]
                break
        if escaped:
            parts.append(line[:-1])
        else:
            parts.append(line)
            yield start, ''.join(parts).strip()
            parts.clear()
            quoted = False
    if parts:
        raise InputError(f'OBO line {start}: unfinished line continuation')


def content(value):
    """Strip trailing qualifiers and decode the basic OBO escapes."""
    decoded = []
    escaped = False
    for char in value:
        if escaped:
            decoded.append({'n': '\n', 't': '\t', 'W': ' '}.get(char, char))
            escaped = False
        elif char == '\\':
            escaped = True
        elif char == '{':
            break
        else:
            decoded.append(char)
    return ''.join(decoded).strip()


class Ontology:
    def __init__(self):
        self.terms = {}
        self.aliases = {}
        self.metadata = {}

    @classmethod
    def read(cls, stream):
        ontology = cls()
        stanza = 'header'
        term = None
        seen = set()
        for number, line in logical_lines(stream):
            if not line:
                continue
            if line.startswith('[') and line.endswith(']'):
                if term:
                    ontology.add(term)
                stanza = line[1:-1]
                term = Term(number) if stanza == 'Term' else None
                seen = set()
                continue
            tag, sep, raw = line.partition(':')
            if not sep:
                raise InputError(f'OBO line {number}: expected tag: value')
            if stanza == 'header' and tag in ('format-version', 'data-version', 'ontology'):
                ontology.metadata[tag] = content(raw)
            if term is None or tag not in {'id', 'name', 'namespace', 'is_obsolete', 'alt_id',
                                            'replaced_by', 'consider', 'use_term'}:
                continue
            value = content(raw)
            if tag in {'id', 'name', 'namespace', 'is_obsolete'}:
                if tag in seen:
                    raise InputError(f'OBO line {number}: duplicate {tag} in term')
                seen.add(tag)
            if tag in {'id', 'alt_id', 'replaced_by', 'consider', 'use_term'}:
                if not value or any(char.isspace() for char in value):
                    raise InputError(f'OBO line {number}: expected one identifier for {tag}')
            if tag == 'id':
                term.identifier = value
            elif tag == 'name':
                term.name = value
            elif tag == 'namespace':
                term.namespace = value
            elif tag == 'is_obsolete':
                if value not in ('true', 'false'):
                    raise InputError(f'OBO line {number}: invalid is_obsolete value {value!r}')
                term.obsolete = value == 'true'
            else:
                refs = {'alt_id': term.aliases, 'replaced_by': term.replacements,
                        'consider': term.suggestions, 'use_term': term.suggestions}
                refs[tag].append(Reference(value, number))
        if term:
            ontology.add(term)
        if not ontology.terms:
            raise InputError('OBO: no [Term] stanzas found')
        return ontology

    def add(self, term):
        identifier = term.identifier
        if not identifier:
            raise InputError(f'OBO line {term.line}: term has no id')
        if identifier in self.terms or identifier in self.aliases:
            raise InputError(f'OBO line {term.line}: identifier already claimed: {identifier}')
        if not term.obsolete and (term.replacements or term.suggestions):
            raise InputError(f'OBO line {term.line}: live term {identifier} declares a successor')
        self.terms[identifier] = term
        for alias in term.aliases:
            previous = self.aliases.get(alias.target)
            if alias.target in self.terms or (previous and previous.target != identifier):
                raise InputError(f'OBO line {alias.line}: identifier already claimed: {alias.target}')
            self.aliases.setdefault(alias.target, Reference(identifier, alias.line))


def resolve(ontology, identifier):
    """Iterative DFS. Keep revisits as edges but expand shared subtrees only once."""
    edges = []
    nodes = []
    cycles = []
    reasons = {}
    endpoints = {}
    suggestions = {}

    def visit(node):
        alias = ontology.aliases.get(node)
        term = ontology.terms.get(node)
        outgoing = []

        def add_edge(rel, ref):
            edges.append({'from': node, 'relation': rel, 'to': ref.target, 'obo_line': ref.line})
            if rel == 'consider':
                suggestions[ref.target] = None
            else:
                outgoing.append(ref.target)

        if alias:
            state = 'alias'
            add_edge('alt_id', alias)
        elif term is None:
            state = 'missing'
            if not node:
                reasons['empty_id'] = None
            else:
                reasons['unknown_id' if node == identifier else 'missing_target'] = None
        elif not term.obsolete:
            state = 'current'
            endpoints[node] = None
        else:
            state = 'obsolete'
            for ref in term.replacements:
                add_edge('replaced_by', ref)
            for ref in term.suggestions:
                add_edge('consider', ref)
            if len(set(outgoing)) > 1:
                reasons['multiple_replacements'] = None
            if not outgoing:
                reasons['consider_only' if term.suggestions else 'no_replacement'] = None
        nodes.append({'id': node, 'state': state, 'name': term.name if term else '',
                      'namespace': term.namespace if term else '',
                      'obo_line': term.line if term else (alias.line if alias else None)})
        return iter(outgoing)

    path = [identifier]
    positions = {identifier: 0}
    finished = set()
    stack = [visit(identifier)]
    while stack:
        child = next(stack[-1], None)
        if child is None:
            finished.add(path[-1])
            del positions[path.pop()]
            stack.pop()
        elif child in positions:
            reasons['cycle'] = None
            cycles.append(path[positions[child]:] + [child])
        elif child not in finished:
            positions[child] = len(path)
            path.append(child)
            stack.append(visit(child))
    target = next(iter(endpoints)) if not reasons and len(endpoints) == 1 else None
    status = 'review' if target is None else ('current' if target == identifier else 'migrated')
    candidate_details = []
    for role, identifiers in (('endpoint', endpoints), ('consider', suggestions)):
        for value in identifiers:
            alias = ontology.aliases.get(value)
            primary = alias.target if alias else value
            term = ontology.terms.get(primary)
            state = 'unknown' if term is None else ('obsolete' if term.obsolete else 'current')
            candidate_details.append({'role': role, 'id': value, 'primary_id': primary if term else None,
                                      'state': state, 'name': term.name if term else '',
                                      'namespace': term.namespace if term else ''})
    return {'input_id': identifier, 'status': status, 'target': target, 'reasons': list(reasons),
            'endpoints': list(endpoints), 'suggestions': list(suggestions), 'nodes': nodes,
            'edges': edges, 'cycles': cycles, 'candidate_details': candidate_details}
