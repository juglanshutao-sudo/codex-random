"""Measure SDL disk-backend playback against the decoded edition."""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np


def inspect(capture):
    recorded = Path(capture).read_bytes()
    reference = subprocess.check_output(['ffmpeg','-v','error','-i','edition/album.flac',
                                         '-f','s16le','-acodec','pcm_s16le','-'])
    # Seek by interior stereo frames, then check *every* non-silent frame.
    anchor = 12000
    offset = recorded.find(reference[anchor:anchor+1024]) - anchor
    assert offset >= 0 and offset % 4 == 0, 'missing PCM anchor'
    frames = np.frombuffer(reference,'<i2').reshape(-1,2)
    active = np.where(np.any(frames != 0,axis=1))[0]
    first, end = int(active[0])*4, (int(active[-1])+1)*4
    assert recorded[offset+first:offset+end] == reference[first:end]
    return dict(sdl_bytes=len(recorded), leading_device_bytes=offset,
                first_nonsilent_frame=first//4, last_nonsilent_frame=end//4-1,
                verified_frames_inclusive=(end-first)//4, nonzero_frames=len(active),
                equal=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture')
    print(json.dumps(inspect(parser.parse_args().capture),indent=2))
