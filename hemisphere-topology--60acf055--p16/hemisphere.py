"""Audit the combinatorial topology of indexed polygon meshes."""
import argparse
from contextlib import nullcontext
import json
import os
from pathlib import Path
import sys
import tempfile

from certificates import CertificateError, replay
from mesh_io import read_json, read_obj
from surface import MeshError, analyze


def compact(values, limit=12):
    if len(values) <= limit:
        return str(values)
    return f"{values[:limit]} … ({len(values)} total; see --json)"


def describe(r):
    lines = [f"{r['face_count']} faces | {r['vertex_count']} vertices | {len(r['components'])} components",
             'All face and vertex IDs below are zero-based.']
    if r['format'] == 'obj':
        lines.append('OBJ vertex numbers = IDs + 1. OBJ line numbers below are one-based.')
    if r['unused_vertex_count']:
        lines.append(f"unused vertices: {r['unused_vertex_count']} | inclusive ranges {compact(r['unused_vertex_ranges'])}")
    for n,c in enumerate(r['components']):
        lines.extend(['',f"Component {n}  V={c['V']} E={c['E']} F={c['F']} chi={c['chi']}",
                      f"  faces {compact(c['face_ids'])}"])
        relevant = set()
        if c['manifold']:
            lines.append(f"  manifold | {'orientable' if c['orientable'] else 'non-orientable'} | genus {c['genus'] if c['genus'] is not None else 'undefined'}")
            loops = c['boundary_loops']
            lines.append(f"  boundary loops {len(loops)}")
            for loop in loops:
                lines.append(f"    {compact(loop)}")
            if c['orientable']:
                lines.append(f"  reverse face windings {compact(c['flip_faces'])}")
                relevant.update(c['flip_faces'])
            else:
                lines.append('  orientation conflict (required flip XOR around circuit = 1)')
                for step in c['conflict_cycle']:
                    lines.append(f"    face {step['from']} -> {step['to']} across {step['edge']} xor={step['xor']}")
                    relevant.update([step['from'],step['to']])
        else:
            lines.append(f"  invalid surface | {len(c['edge_connected_sheets'])} edge-connected sheets | {len(c['boundary_edges'])} one-face edges")
            for item in c['bad_edges']:
                lines.append(f"  bad edge {item['edge']} touches faces {compact(item['faces'])}")
                relevant.update(item['faces'])
            for item in c['bad_vertices']:
                lines.append(f"  bad vertex {item['vertex']} | face fans {item['fans']} | branching (neighbor, degree) {item['branch_degrees']}")
                for fan in item['fans']:
                    relevant.update(fan)
            for ids in c['duplicate_face_groups']:
                lines.append(f"  duplicate face rings {compact(ids)}")
                relevant.update(ids)
        if r['face_lines'] is not None and relevant:
            pairs = [(f,r['face_lines'][f]) for f in sorted(relevant)]
            lines.append(f"  (face ID, OBJ line) {compact(pairs)}")
    return '\n'.join(lines) + '\n'


def write_new(path, data):
    # Publish only after the full report reaches disk. link() refuses an existing destination.
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         prefix='.hemisphere-', delete=False) as out:
            tmp = out.name
            out.write(data)
        os.link(tmp, path)
    except FileExistsError:
        raise MeshError(f"output exists: {path} (choose a new path)") from None
    finally:
        if tmp is not None:
            os.unlink(tmp)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mesh', help='OBJ or JSON file, or - for stdin')
    p.add_argument('--format', choices=['obj','json'], help='override file suffix (required for stdin)')
    p.add_argument('--json', action='store_true', help='emit the full machine-readable report')
    p.add_argument('--verify', type=Path, metavar='REPORT', help='replay an earlier JSON report against this mesh')
    p.add_argument('-o','--output', type=Path, help='write a new report (default stdout)')
    p.add_argument('--require', choices=['manifold','orientable','closed-orientable'],
                   help='exit 1 if this condition fails on any face component or no faces exist')
    args = p.parse_args(argv)
    kind = args.format or Path(args.mesh).suffix[1:].lower()
    if kind not in ('obj','json'):
        p.error('specify --format obj or --format json')
    try:
        stream = nullcontext(sys.stdin) if args.mesh == '-' else open(args.mesh,encoding='utf-8-sig')
        with stream as inp:
            faces, count, lines = (read_obj if kind=='obj' else read_json)(inp)
        if args.verify is not None:
            with args.verify.open(encoding='utf-8-sig') as stream:
                report = json.load(stream)
            result = replay(faces,count,kind,lines,report)
            message = f"Verified mesh certificate (components={result['components']}, faces={result['faces']}).\n"
        else:
            report = analyze(faces,count)
            report.update(format=kind,face_lines=lines)
            result = report
            message = None
        if args.json:
            output = json.dumps(result,indent=2,ensure_ascii=False) + '\n'
        else:
            output = message if message is not None else describe(report)
        if args.output is None:
            sys.stdout.write(output)
        else:
            write_new(args.output,output)
        if args.require:
            comps = report['components']
            good = bool(comps) and all(c['manifold'] for c in comps)
            if args.require != 'manifold':
                good = good and all(c['orientable'] for c in comps)
            if args.require == 'closed-orientable':
                good = good and all(not c['boundary_edges'] for c in comps)
            return 0 if good else 1
        return 0
    except CertificateError as exc:
        print(f'hemisphere: certificate mismatch: {exc}', file=sys.stderr)
        return 1
    except (ValueError, OSError, RecursionError) as exc:
        print(f'hemisphere: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
