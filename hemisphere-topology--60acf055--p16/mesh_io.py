"""The documented OBJ subset and zero-based JSON input."""
import json
from decimal import Decimal, InvalidOperation
import re

from surface import MeshError, validate_face


INTEGER = re.compile(r'[+-]?[0-9]+\Z')
DECIMAL = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z')


def coords(values, lengths, location, text=False):
    if not isinstance(values, list) or len(values) not in lengths:
        raise MeshError(f"{location}: expected {'/'.join(map(str,lengths))} coordinates")
    for value in values:
        if text:
            valid = DECIMAL.fullmatch(value) is not None
        else:
            valid = type(value) is int or (isinstance(value, Decimal) and value.is_finite())
        if not valid:
            raise MeshError(f"{location}: coordinates must be finite decimal numbers")


def obj_index(token, count, location):
    if not INTEGER.fullmatch(token):
        raise MeshError(f"{location}: invalid index {token!r}")
    n = int(token)
    result = n - 1 if n > 0 else count + n
    if n == 0 or result < 0 or result >= count:
        raise MeshError(f"{location}: index {token} outside {count} previously defined entries")
    return result


def read_obj(stream):
    counts = {'v':0,'vt':0,'vn':0}
    lengths = {'v':(3,4),'vt':(1,2,3),'vn':(3,)}
    faces, face_lines = [], []
    for line, raw in enumerate(stream, 1):
        tokens = raw.partition('#')[0].split()
        if not tokens:
            continue
        op, *values = tokens
        loc = f"line {line} ({op})"
        if op in counts:
            coords(values, lengths[op], loc, text=True)
            counts[op] += 1
        elif op == 'f':
            face = []
            for value in values:
                fields = value.split('/')
                if len(fields) > 3 or not fields[-1] or not fields[0]:
                    raise MeshError(f"{loc}: invalid face corner {value!r}")
                face.append(obj_index(fields[0], counts['v'], loc))
                for tag, token in zip(('vt','vn'), fields[1:]):
                    if token:
                        obj_index(token, counts[tag], loc)
            validate_face(face, counts['v'], loc)
            faces.append(face)
            face_lines.append(line)
        elif op not in ('o','g','s','usemtl','mtllib'):
            raise MeshError(f"{loc}: unsupported OBJ record")
    return faces, counts['v'], face_lines


def read_json(stream):
    try:
        data = json.load(stream, parse_float=Decimal)
    except InvalidOperation:
        raise MeshError('decimal exponent exceeds the parser range') from None
    if isinstance(data, list):
        return data, None, None
    if not isinstance(data, dict) or 'faces' not in data:
        raise MeshError('expected an array of faces or an object with a faces array')
    unknown = set(data) - {'vertices','vertex_count','faces'}
    if unknown:
        raise MeshError('unknown fields: ' + ', '.join(sorted(unknown)))
    count = data.get('vertex_count')
    if 'vertex_count' in data and (type(count) is not int or count < 0):
        raise MeshError('vertex_count must be a nonnegative integer')
    if 'vertices' in data:
        vertices = data['vertices']
        if not isinstance(vertices, list):
            raise MeshError('vertices must be an array of coordinates')
        for i, v in enumerate(vertices):
            coords(v, (2,3,4), f'vertex {i}')
        if count is not None and count != len(vertices):
            raise MeshError('vertices and vertex_count disagree')
        count = len(vertices)
    return data['faces'], count, None
