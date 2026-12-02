"""Measure local EPUB audio by decoding the first audio stream with FFprobe."""
from decimal import Decimal, InvalidOperation
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

FORMATS = {
    'audio/mpeg': ('mp3', 'mp3'),
    'audio/mp4': ('mov', 'aac'),
    'audio/ogg; codecs=opus': ('ogg', 'opus'),
}


def inspect_audio(book, asset, media_type, executable):
    demuxer, expected_codec = FORMATS[media_type]
    with TemporaryDirectory(prefix='readalong-') as folder:
        path = Path(folder)/'media'
        with book.open(asset) as source, path.open('wb') as dest:
            shutil.copyfileobj(source, dest)
        # Force the declared local demuxer; never dispatch a ZIP member as a playlist.
        command = [executable, '-v', 'error', '-protocol_whitelist', 'file', '-f', demuxer,
                   '-select_streams', 'a:0', '-show_frames', '-show_streams', '-show_entries',
                   'stream=codec_name,sample_rate,profile,duration:frame=nb_samples:stream_tags=:stream_disposition=',
                   '-of', 'compact=p=1:nk=0', str(path)]
        samples = 0
        stream = {}
        # FFprobe emits a row per frame. Count the samples as they arrive.
        with (Path(folder)/'errors').open('w+b') as errors:
            with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=errors, text=True) as proc:
                for line in proc.stdout:
                    kind, _, info = line.rstrip().partition('|')
                    fields = dict(part.split('=', 1) for part in info.split('|') if '=' in part)
                    if kind == 'frame':
                        samples += int(fields.get('nb_samples', 0))
                    elif kind == 'stream':
                        stream = fields
                status = proc.wait()
            errors.seek(0)
            failure = errors.read(1)
        if status or failure:
            raise ValueError('FFprobe could not decode the declared audio stream')
    codec = stream.get('codec_name')
    if codec != expected_codec or (codec == 'aac' and stream.get('profile') != 'LC'):
        raise ValueError(f"Expected {expected_codec}, found {codec or 'no audio stream'} ({stream.get('profile')})")
    rate = int(stream.get('sample_rate', 0))
    if rate <= 0 or samples <= 0:
        raise ValueError('Empty or unmeasurable audio stream')
    extent = Decimal(samples) / rate
    try:
        stream_duration = Decimal(stream.get('duration', 'N/A'))
    except InvalidOperation:
        stream_duration = None
    if stream_duration is not None and stream_duration.is_finite() and stream_duration > 0:
        extent = min(extent, stream_duration)
    return dict(codec=codec, profile=stream.get('profile'), sample_rate=rate, decoded_samples=samples,
                duration_s=format(extent.quantize(Decimal('.000000001')).normalize(), 'f'),
                stream_duration_s=str(stream_duration) if stream_duration is not None else None)
