"""Verify a saved binaural render against its source scene and physical WAV."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import wave
from azimuth import SceneError, digest, json_load, run


def verify(scene, bundle):
    report = json_load(bundle / 'report.json')
    if not isinstance(report, dict):
        raise SceneError('saved report must be a JSON object')
    block = report.get('block')
    if type(block) is not int or block < 1:
        raise SceneError('invalid block size in report')
    with TemporaryDirectory() as tmp:
        reproduced = run(scene, Path(tmp)/'render', block)
    different = sorted(key for key in reproduced.keys() | report.keys()
                       if key not in report or key not in reproduced
                       or json.dumps(report[key], sort_keys=True) != json.dumps(reproduced[key], sort_keys=True))
    if different:
        raise SceneError('saved report differs from replay: '+', '.join(different))
    if digest(bundle/'stereo.wav')!=reproduced['stereo_sha256']:
        raise SceneError('saved stereo.wav differs from replay')
    return dict(verified=True,input_files=len(reproduced['input_sha256']),
                frames=reproduced['output_frames'],sha256=reproduced['stereo_sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('scene',type=Path)
    p.add_argument('bundle',type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(verify(a.scene,a.bundle),indent=2))
    except (OSError,EOFError,ValueError,wave.Error) as exc:
        p.exit(2,f'replay error: {exc}\n')
