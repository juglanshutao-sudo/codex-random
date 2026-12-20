"""Exercise the Gold 200 roll through separate Roll Base CLI processes."""
import argparse
import csv
import hashlib
import json
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import tifffile

PROJECT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = PROJECT / 'workorder' / 'gold200'
FLAGS = {'sensor_dark': 1, 'sensor_light': 2, 'above_base': 4,
         'output_white': 8, 'output_black': 16}
EDIT = '03'       # film 18, blue density exceeds the shared white point
BYPASS = '02'     # film 17, extensive blue black-end mapping


def read(path):
    return json.loads(path.read_text())


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + '\n')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def files(directory):
    return {p.name: digest(p) for p in sorted(directory.iterdir()) if p.is_file()}


def measure_sources(directory, records):
    actual = {Path(f['file']).name: digest(directory / Path(f['file']).name) for f in records}
    assert actual == {Path(f['file']).name: f['sha256'] for f in records}
    return actual


def instrument(work, source, commands):
    def run(*args, expect_failure=False):
        proc = subprocess.run([sys.executable, '-B', str(PROJECT / 'rollbase.py'), *map(str, args)],
                              cwd=PROJECT, encoding='utf8', capture_output=True)
        def display(arg):
            for base, var in [(work, '$WORK'), (source, '$SOURCE')]:
                if isinstance(arg, Path) and arg.is_relative_to(base):
                    return '"' + var + '/' + str(arg.relative_to(base)) + '"'
            return shlex.quote(str(arg))
        commands.append('python -B rollbase.py ' + ' '.join(map(display, args)))
        if expect_failure:
            assert proc.returncode == 2, (commands[-1], proc.stdout, proc.stderr)
        elif proc.returncode:
            raise RuntimeError(commands[-1] + '\n' + proc.stdout + proc.stderr)
        return proc.stderr.strip()
    return run


def configure(run, recipe, inputs, source_manifest, maps=None):
    run('init', inputs, recipe, '--linear')
    for name, sample in source_manifest['samples'].items():
        run('set', recipe, sample['frame'], '--' + name.replace('_', '-'), *sample['rect'])
    for i, f in enumerate(source_manifest['frames'], 1):
        fid = f'{i:02d}'
        run('set', recipe, fid, '--crop', *f['crop'], '--check', *f['check'])
        if maps:
            run('map', recipe, fid, maps / f'source-{fid}.png')
    run('lock', recipe)


def editable(path, dest):
    # A sibling keeps all stored relative source paths valid while preserving the proof.
    dest.mkdir()
    copy = dest / 'recipe.json'
    shutil.copyfile(path, copy)
    for f in read(copy)['frames']:
        assert (path.parent / f['path']).resolve() == (dest / f['path']).resolve()
    return copy


def compare_same_depth(a, b):
    # Same depth relative to the sources: even recipe.json must match byte for byte.
    a_files, b_files = files(a), files(b)
    assert a_files == b_files, (a, b, {k for k in a_files | b_files if a_files.get(k) != b_files.get(k)})
    return a_files


def logical_recipe(path):
    cfg = read(path)
    for f in cfg['frames']:
        f['path'] = str((path.parent / f['path']).resolve(strict=True))
    # Moving a recipe changes its path strings, configuration checksum and its
    # dependent lock checksum. load_locked during export verifies those checksums.
    cfg['lock'].pop('configuration')
    cfg['lock'].pop('record_sha256', None)
    return cfg


def compare_positives(a, b, ids):
    for fid in ids:
        name = 'positive-' + fid + '.tif'
        assert digest(a / name) == digest(b / name), (fid, 'healthy frame changed')


def location_oracle(proof):
    """Recompute flag membership, counts, scan-order firsts and bit masks from the source TIFFs."""
    cfg = read(proof / 'recipe.json')
    report = read(proof / 'report.json')
    assert report['flag_bits'] == FLAGS
    with (proof / 'locations.csv').open(newline='') as stream:
        actual = [(r['frame'], r['flag'], r['channel'], int(r['pixels']),
                   int(r['first_source_x']), int(r['first_source_y'])) for r in csv.DictReader(stream)]
    expect = []
    for frm, row in zip(cfg['frames'], report['frames'], strict=True):
        x, y, w, h = frm['crop']
        pixels = tifffile.imread(proof / frm['path'])[y:y+h, x:x+w].astype('float64')
        ref = np.asarray(cfg['lock']['base']) * 65535.0
        gain = np.asarray(cfg['lock']['gain']) * frm['gain']
        span = frm.get('span_OD', cfg['span_OD'])
        fraction = np.log10(ref / np.maximum(pixels, 1)) * gain / span
        # Half the first output code, converted through the linear toe of sRGB.
        conditions = {'sensor_dark': pixels <= 1, 'sensor_light': pixels >= 65534,
                      'above_base': pixels > 1.04 * ref, 'output_white': fraction > 1,
                      'output_black': fraction <= .5 / (65535 * 12.92)}
        mask = np.zeros(pixels.shape, dtype=np.uint8)
        for key, condition in conditions.items():
            mask[condition] |= FLAGS[key]
            for c, channel in enumerate('RGB'):
                indices = np.flatnonzero(condition[:, :, c])
                assert len(indices) == row['counts'][key][c], (frm['id'], key, channel)
                if len(indices):
                    dy, dx = divmod(int(indices[0]), w)
                    expect.append((frm['id'], key, channel, len(indices), x+dx, y+dy))
        if mask.any():
            assert row['flags'] and np.array_equal(mask, tifffile.imread(proof / row['flags']))
        else:
            assert row['flags'] is None
    assert actual == expect, (actual, expect)
    return {'rows': len(actual), 'mask_and_counts': 'matched for every frame, pixel and channel',
            'coordinates': 'zero-based, top left of source linear TIFF (before recipe crop)',
            'sample_rows': [r for r in actual if r[0] == EDIT and r[1] == 'output_white']}


def workflow(work, source, evidence):
    conf = read(source / 'workflow.json')
    entries = conf['frames']
    assert [f['film_frame'] for f in entries] == [13, 17, 18]
    inputs = (source / entries[0]['file']).parent
    assert [p.name for p in sorted(inputs.glob('*.tif'))] == [Path(f['file']).name for f in entries]
    source_hashes = measure_sources(inputs, entries)
    work.mkdir(parents=True, exist_ok=False)
    maps = work / 'maps'
    maps.mkdir()
    commands = []
    run = instrument(work, source, commands)
    cfg = work / 'fresh.json'
    configure(run, cfg, inputs, conf, maps)
    original = work / 'original'
    run('export', cfg, original)
    original_hashes = files(original)
    run('export', original / 'recipe.json', work / 'original-reopened')
    compare_same_depth(original, work / 'original-reopened')
    coordinates = {'original': location_oracle(original)}
    base = read(original / 'report.json')['frames']

    trial, adjusted = work / 'trial-18', work / 'adjusted'
    run('trial', original / 'recipe.json', EDIT, trial, '--span', 1.8)
    run('export', trial / 'recipe.json', adjusted)
    compare_positives(original, adjusted, ['01', '02'])
    original_pixels = tifffile.imread(original / 'positive-03.tif')
    adjusted_pixels = tifffile.imread(adjusted / 'positive-03.tif')
    changed = int(np.count_nonzero((original_pixels != adjusted_pixels).any(axis=2)))
    assert changed
    adjust_report = read(adjusted / 'report.json')['frames']
    assert adjust_report[2]['counts']['output_white'][2] < base[2]['counts']['output_white'][2]
    coordinates['adjusted'] = location_oracle(adjusted)
    run('export', adjusted / 'recipe.json', work / 'adjusted-reopened')
    compare_same_depth(adjusted, work / 'adjusted-reopened')

    rollback = editable(adjusted / 'recipe.json', work / 'rollback-edit')
    run('set', rollback, EDIT, '--shared-span')
    run('lock', rollback)
    run('export', rollback, work / 'rolled-back')
    compare_same_depth(original, work / 'rolled-back')

    bypass_edit = editable(original / 'recipe.json', work / 'bypass-edit')
    run('set', bypass_edit, BYPASS, '--bypass', 'on')
    run('lock', bypass_edit)
    withheld = work / 'withheld'
    run('export', bypass_edit, withheld)
    assert read(withheld / 'report.json')['frames'][1]['status'] == 'BYPASS'
    assert not (withheld / 'positive-02.tif').exists()
    compare_positives(original, withheld, ['01','03'])
    run('export', withheld / 'recipe.json', work / 'withheld-reopened')
    compare_same_depth(withheld, work / 'withheld-reopened')
    coordinates['withheld_readable'] = location_oracle(withheld)

    # Fault injection has its own source copy, lock, output root and recovery.
    fault = work / 'fault'
    fault.mkdir()
    fault_inputs = fault / 'inputs'
    shutil.copytree(inputs, fault_inputs)
    fault_cfg = fault / 'recipe.json'
    configure(run, fault_cfg, fault_inputs, conf)
    broken = fault_inputs / Path(entries[1]['file']).name
    broken.write_bytes(b'R1 staged interruption of a source copy\n')
    bad_sha = digest(broken)
    rejected = fault / 'must-not-publish'
    active_error = run('export', fault_cfg, rejected, expect_failure=True)
    assert not rejected.exists() and not list(fault.glob('.must-not-publish-*'))
    run('set', fault_cfg, BYPASS, '--bypass', 'on')
    run('lock', fault_cfg)
    isolated = fault / 'isolated'
    run('export', fault_cfg, isolated)
    compare_positives(original, isolated, ['01','03'])
    skipped = read(isolated / 'report.json')['frames'][1]
    assert skipped['frame'] == BYPASS and skipped['status'] == 'BYPASS'
    assert skipped['source_state'] == 'changed' and skipped['source_sha256'] == source_hashes[broken.name]
    assert skipped['observed_sha256'] == bad_sha and skipped['counts'] is None
    assert not skipped['positive'] and not skipped['flags']
    with (isolated / 'locations.csv').open(newline='') as stream:
        assert all(row['frame'] != BYPASS for row in csv.DictReader(stream))
    run('export', isolated / 'recipe.json', fault / 'isolated-reopened')
    compare_same_depth(isolated, fault / 'isolated-reopened')
    shutil.copyfile(inputs / broken.name, broken)
    assert measure_sources(fault_inputs, entries) == source_hashes
    run('set', fault_cfg, BYPASS, '--bypass', 'off')
    run('lock', fault_cfg)
    run('export', fault_cfg, fault / 'recovered')
    compare_positives(original, fault / 'recovered', ['01','02','03'])
    for name in ['locations.csv', 'contact.jpg', 'rescan.csv', 'report.json']:
        assert digest(original/name) == digest(fault/'recovered'/name)
    assert source_hashes == measure_sources(inputs, entries)
    assert original_hashes == files(original)
    summary = {'source_sha256':source_hashes,
               'baseline': {f['frame']:{k:f[k] for k in ['status','issues','counts']} for f in base},
               'manual_frame_18': {'shared_span_OD':read(cfg)['span_OD'],'trial_span_OD':1.8,
                                   'white_RGB_before':base[2]['counts']['output_white'],
                                   'white_RGB_after':adjust_report[2]['counts']['output_white'],
                                   'changed_pixels':changed,'unchanged_positives':['13','17'],
                                   'rolled_back': 'entire proof byte-identical'},
               'bypass_frame_17': 'operator withholds intact scan for black-end review; 13/18 unchanged',
               'copy_fault_frame_17': {'fault':'deliberately truncated copy, unrelated to original film condition',
                                       'expected_sha256':source_hashes[broken.name], 'injected_sha256':bad_sha,
                                       'active_rejection':active_error.replace(str(work),'$WORK'),
                                       'bypass_report':skipped,'restored':'all three positives, report, contact sheet and CSV match originals'},
               'coordinate_oracle':coordinates, 'unmodified_source_and_original_proof':True,
               'identical_reopened_proofs':['original','adjusted','withheld','fault/isolated'],
               'original_artifact_sha256':original_hashes,
               'recipe_hash_scope':'temporary original/ proof; relative source paths are sealed per destination',
               'rollbase_py_sha256': digest(PROJECT / 'rollbase.py')}
    save(work / 'result.json', summary)
    (work / 'commands.txt').write_text('# From project root, set WORK to a fresh output directory and SOURCE to workorder/gold200.\n'
                                        '# Python creates working directories, copies edit recipes and injects a temporary fault between these CLI calls.\n'
                                        + '\n'.join(commands) + '\n')
    if evidence:
        evidence.mkdir(parents=True, exist_ok=False)
        # Publish a fresh real CLI proof in its actual final location, so its relative recipe opens anywhere in the checkout.
        run('export', original / 'recipe.json', evidence / 'proof')
        assert all(digest(evidence/'proof'/n)==d for n,d in original_hashes.items() if n != 'recipe.json')
        deep = work / 'fresh session' / 'nested'
        deep.mkdir(parents=True)
        run('export', evidence / 'proof' / 'recipe.json', deep / 'reopened')
        assert logical_recipe(evidence/'proof'/'recipe.json') == logical_recipe(deep/'reopened'/'recipe.json')
        for name, recorded in original_hashes.items():
            if name != 'recipe.json':
                assert digest(deep/'reopened'/name) == recorded
        summary['delivered_proof_sha256'] = files(evidence/'proof')
        summary['nested_reopen'] = 'all media, masks, CSV and report byte-identical; calibration, resolved source paths and settings identical'
        save(work / 'result.json', summary)
        for src, name in [(work/'result.json','result.json'),(work/'commands.txt','commands.txt'),
                          (trial/'comparison.jpg','frame-18-trial.jpg'),(maps/'source-01.png','samples-13.png'),
                          (isolated/'contact.jpg','isolation-contact.jpg'),(isolated/'report.json','isolation-report.json')]:
            shutil.copyfile(src, evidence/name)
    print(json.dumps({k: summary[k] for k in ['manual_frame_18','coordinate_oracle']}, indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path,help='Fresh directory for the complete workflow, intermediates and replay evidence')
    parser.add_argument('--source',type=Path,default=DEFAULT_SOURCE,help='Folder containing workflow.json and the three linear TIFFs')
    parser.add_argument('--evidence',type=Path,help='Optionally publish a new folder holding the portable proof and selected evidence')
    args=parser.parse_args()
    workflow(args.work.resolve(), args.source.resolve(), args.evidence.resolve() if args.evidence else None)
