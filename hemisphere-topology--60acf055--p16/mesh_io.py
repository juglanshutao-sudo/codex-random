"""The documented OBJ subset and zero-based JSON input."""
import json
import math
import re

from surface import MeshError, validate_face


INTEGER = re.compile(r'[+-]?[0-9]+\Z')


def coords(values, lengths, location, text=False):
    if not isinstance(values, list) or len(values) not in lengths:
        raise MeshError(f"{location}: expected {'/'.join(map(str,lengths))} coordinates")
    try:
        for value in values:
            if not text and type(value) not in (int, float):
                raise ValueError
            if not math.isfinite(float(value)):
                raise ValueError
    except (ValueError, OverflowError):
        raise MeshError(f"{location}: coordinates must be finite numbers") from None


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
    data = json.load(stream)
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
