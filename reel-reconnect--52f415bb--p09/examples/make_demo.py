"""Build original camera-card fixtures and a nested editorial cut."""
import argparse
from pathlib import Path
import subprocess
import opentimelineio as otio

FPS = 24000 / 1001
OT = otio.opentime
S = otio.schema


def interval(start, length):
    return OT.TimeRange(OT.RationalTime(start, FPS), OT.RationalTime(length, FPS))


def clip(label, name, start, length):
    ref = S.ExternalReference(target_url=f'file:///offline/CARD-A/{name}',
                              available_range=interval(86400, 48), metadata={'reel': 'A'})
    return S.Clip(name=label, source_range=interval(start, length), media_reference=ref)


def movie(path, color, count, timecode):
    path.parent.mkdir(parents=True, exist_ok=True)
    command = ['ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
               f'color={color}:s=64x48:r=24000/1001', '-frames:v', str(count),
               '-threads', '1', '-c:v', 'mpeg4']
    if timecode:
        command.extend(['-timecode', timecode])
    subprocess.run([*command, str(path)], check=True)


def build(root):
    root.mkdir(parents=True, exist_ok=True)
    tl = S.Timeline(name='Night shift', metadata={'editor': 'reel demo'})
    track, nested, inner = S.Track(name='Assembly'), S.Stack(name='Insert'), S.Track(name='Second angle')
    first = clip('Door opens', 'C0001.mov', 86400, 6)
    first.set_media_references({'original': first.media_reference,
                                'proxy': S.ExternalReference(target_url='file:///offline/proxy.mov')}, 'original')
    second = clip('Same roll, later cut', 'C0001.mov', 86442, 6)
    second.set_media_references({'original': second.media_reference}, 'original')
    track.append(first)
    inner.append(second)
    nested.append(inner)
    track.append(nested)
    track.append(clip('Sign', 'Slate%20%2520.mov', 86402, 2))
    track.append(clip('Lost insert', 'missing.mov', 86410, 3))
    track.append(S.Clip(name='Generated', media_reference=S.GeneratorReference(generator_kind='SolidColor'),
                        source_range=interval(0, 3)))
    tl.tracks.append(track)
    otio.adapters.write_to_file(tl,str(root/'edit.otio'))
    media = root/'media'
    for folder, color, count, tc in [('CARD-A','red',48,'01:00:00:00'),
                                     ('CARD-B','blue',48,'01:00:00:00'),
                                     ('SHORT','green',47,'01:00:00:00'),
                                     ('WRONG-TC','black',48,'00:00:00:01'),
                                     ('NO-TC','white',48,None)]:
        movie(media/folder/'C0001.mov',color,count,tc)
    movie(media/'CARD-A'/'Slate %20.mov','orange',48,'01:00:00:00')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    build(parser.parse_args().directory)
