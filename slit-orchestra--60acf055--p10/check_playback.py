"""Play the released WAV through FFplay and compare the ALSA device's PCM capture."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import wave

root = Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('wav',nargs='?',type=Path,default=root/'release/slit-orchestra.wav')
source=parser.parse_args().wav
with tempfile.TemporaryDirectory() as directory:
    location = Path(directory)
    output = location / 'played.raw'
    config = location / 'alsa.conf'
    config.write_text(f'pcm.null {{ type null }}\npcm.!default {{ type file slave.pcm "null" file "{output}" format "raw" }}\n')
    env = dict(os.environ, ALSA_CONFIG_PATH=str(config), SDL_AUDIODRIVER='alsa')
    cmd = ['ffplay','-hide_banner','-loglevel','info','-nodisp','-autoexit','-stats',str(source)]
    process = subprocess.run(cmd,env=env,check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=65)
    for line in process.stdout.decode(errors='replace').splitlines():
        if 'Duration:' in line or 'Audio:' in line:print(line.strip())
    with wave.open(str(source)) as wav:
        pcm = wav.readframes(wav.getnframes())
    device = output.read_bytes()
    start = device.find(pcm)
    if start < 0:raise AssertionError('full WAV PCM sequence missing from playback device')
    print(f'Full {len(pcm)} PCM bytes found without interruption in {len(device)} device bytes at offset {start}.')
    print('ALSA file device; physical loudspeaker not measured.')
