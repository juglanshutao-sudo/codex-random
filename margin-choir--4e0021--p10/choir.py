"""Compile an offline audio-described edition, its WebVTT captions and timing map."""
import argparse
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as F
import json
import html
import math
from pathlib import Path
import re
import subprocess
import tempfile
import wave

import numpy as np

RATE = 48000
FF = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-threads', '1', '-filter_threads', '1']


def probe(path, *opts):
    args = ['ffprobe', '-v', 'error', *opts, '-of', 'json', str(path)]
    return json.loads(subprocess.check_output(args))


def picture_info(path):
    streams = probe(path, '-show_streams')['streams']
    video = next((s for s in streams if s['codec_type'] == 'video'), None)
    if video is None:
        raise ValueError('source needs a video track')
    fps, tick = F(video['avg_frame_rate']), F(video['time_base'])
    if not 1 <= fps <= 120:
        raise ValueError('expected a constant rate of 1–120 frames per second')
    rows = probe(path, '-select_streams', 'v:0', '-show_frames',
                 '-show_entries', 'frame=best_effort_timestamp')['frames']
    if not rows or any(abs(int(row['best_effort_timestamp'])*tick-i/fps) > tick/2
                       for i, row in enumerate(rows)):
        raise ValueError('expected a constant-frame-rate, zero-origin source')
    if any(s.get('side_data_type') == 'Display Matrix' for s in video.get('side_data_list', [])):
        raise ValueError('bake video rotation into pixels before authoring')
    if video.get('sample_aspect_ratio', '1:1') not in ('1:1', 'N/A'):
        raise ValueError('source must have square pixels')
    if video['width'] % 2 or video['height'] % 2:
        raise ValueError('source must have even picture dimensions')
    return fps, len(rows), video['width'], video['height'], any(s['codec_type']=='audio' for s in streams)


def decode_audio(path, align=False):
    args = [*FF, '-i', str(path), '-map', '0:a:0', '-vn']
    if align:
        args += ['-af', 'aresample=48000:async=1:first_pts=0']
    data = subprocess.check_output([*args, '-ar', str(RATE), '-ac', '2', '-f', 'f32le', '-'])
    samples = np.frombuffer(data, '<f4').reshape(-1, 2)
    if not np.isfinite(samples).all():
        raise ValueError(f'invalid audio samples in {path.name}')
    return samples


def stamp_ms(value):
    m = re.fullmatch(r'(?:(\d{2,}):)?([0-5]\d):([0-5]\d)\.(\d{3})', value)
    if not m:
        raise ValueError(f'invalid WebVTT timestamp {value}')
    h, m, s, ms = [int(number or 0) for number in m.groups()]
    return ((h*60+m)*60+s)*1000+ms


def stamp(value):
    h, rem = divmod(value, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f'{h:02}:{m:02}:{s:02}.{ms:03}'


@dataclass
class Caption:
    start: int
    end: int
    text: str
    ident: str = ''
    settings: str = ''


def read_vtt(path):
    blocks = re.split(r'\n[ \t]*\n', path.read_text(encoding='utf-8-sig').strip())
    if blocks[0] != 'WEBVTT':
        raise ValueError('expected a plain WEBVTT header')
    cues = []
    for block in blocks[1:]:
        if re.match(r'^NOTE(?:[ \n]|$)', block):
            continue
        lines = block.splitlines()
        ident = '' if '-->' in lines[0] else lines.pop(0)
        if not lines:
            raise ValueError('expected a caption timing line')
        m = re.fullmatch(r'(\S+)\s+-->\s+(\S+)(.*)', lines.pop(0))
        if not m or not lines:
            raise ValueError('invalid or empty caption; use plain WebVTT cues')
        begin, end = map(stamp_ms, m.groups()[:2])
        body = '\n'.join(lines)
        if re.search(r'<(?:\d{2,}:)?\d{2}:\d{2}\.\d{3}>', body):
            raise ValueError('word-level WebVTT timestamp tags are unsupported')
        if end <= begin or (cues and begin < cues[-1].end):
            raise ValueError('source captions must be ordered, disjoint and nonempty')
        cues.append(Caption(begin, end, body, ident, m.group(3)))
    return cues


def write_vtt(path, captions):
    blocks = ['WEBVTT']
    for c in sorted(captions, key=lambda x: x.start):
        lines = [c.ident] if c.ident else []
        blocks.append('\n'.join([*lines, f'{stamp(c.start)} --> {stamp(c.end)}{c.settings}', c.text]))
    path.write_text('\n\n'.join(blocks)+'\n', encoding='utf-8')


def span(a, b, limit, label):
    if not (type(a) is int and type(b) is int and 0 <= a <= b <= limit):
        raise ValueError(f'{label}: frame interval must be ordered integers in [0,{limit}]')


def resolve(root, value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('expected a local file path')
    path = (root/value).resolve()
    if not path.is_file():
        raise ValueError(f'missing input {path}')
    return path


def compile_sheet(sheet):
    doc = json.loads(sheet.read_text(encoding='utf-8'))
    if not isinstance(doc, dict) or doc.get('schema') != 1:
        raise ValueError('expected a schema 1 JSON sheet')
    language = doc.get('language', 'und')
    if not isinstance(language, str) or not re.fullmatch(r'[a-z]{3}', language):
        raise ValueError('language must be a three-letter lowercase ISO 639-2 code')
    source = resolve(sheet.parent, doc['video'])
    fps, n, w, h, audio = picture_info(source)
    captions = read_vtt(resolve(sheet.parent, doc['captions']))
    locked = [(F(c.start,1000)*fps, F(c.end,1000)*fps) for c in captions]
    if any(end > n for _, end in locked):
        raise ValueError('caption exceeds source duration')
    for pair in doc.get('protected', []):
        a, b = pair
        span(a,b,n,'protected')
        if a==b:
            raise ValueError('protected ranges must have positive length')
        locked.append((a,b))
    cues, tracks = [], []
    recordings = {}
    holds = Counter()
    occupied_end = 0
    seen = set()
    shift = 0
    for item in doc['cues']:
        ident, a, b = item['id'], item['start_frame'], item['end_frame']
        if not isinstance(ident,str) or not ident.strip() or ident in seen:
            raise ValueError('cue IDs must be unique nonempty strings')
        seen.add(ident)
        span(a,b,n,ident)
        if a < occupied_end:
            raise ValueError(f'{ident}: overlapping or out-of-order source cue window')
        if item['mode'] not in ('inline','extend') or not isinstance(item['text'],str) or not item['text'].strip():
            raise ValueError(f'{ident}: specify mode inline/extend and spoken text')
        # Empty lines terminate a WebVTT block. Preserve intentional line breaks within one cue.
        text = '\n'.join(line.strip() for line in item['text'].splitlines() if line.strip())
        clip = resolve(sheet.parent, item['clip'])
        if clip not in recordings:
            recordings[clip] = decode_audio(clip)
        samples = recordings[clip]
        if not len(samples) or np.max(np.abs(samples)) < 1e-5:
            raise ValueError(f'{ident}: empty or silent narration')
        start = a+shift
        sample0 = round(start*RATE/fps)
        frames = math.ceil(F((sample0+len(samples)), RATE)*fps - start)
        while round((start+frames-1)*RATE/fps) >= sample0+len(samples):
            frames -= 1
        hold = max(0, frames-(b-a))
        if hold and item['mode']=='inline':
            raise ValueError(f'{ident}: voice exceeds inline window by {hold} frames')
        voiced_end = min(F(b), F(a) + F(len(samples),RATE)*fps)
        if any((a < end and lo < voiced_end and a < voiced_end) or (hold and lo < b < end)
               for lo,end in locked):
            raise ValueError(f'{ident}: narration or hold intersects a protected interval')
        cues.append(dict(id=ident, mode=item['mode'], start_frame=a, end_frame=b,
                         output_start_frame=start, output_start_sample=sample0,
                         voice_samples=len(samples), hold_frames=hold, text=text))
        tracks.append(samples)
        holds[b] += hold
        shift += hold
        occupied_end = b
    def mapped(ms, include):
        instant = F(ms,1000)*fps
        extra = sum(count for at,count in holds.items() if at < instant or (include and at==instant))
        return round(ms + extra*1000/fps)
    output_caps = [Caption(mapped(c.start,True),mapped(c.end,False),c.text,c.ident,c.settings) for c in captions]
    for cue in cues:
        s = cue['output_start_sample']
        output_caps.append(Caption(round(F(s*1000,RATE)),round(F((s+cue['voice_samples'])*1000,RATE)),
                                   '[Audio description] '+html.escape(cue['text'], quote=False)))
    segments = []
    last=cursor=0
    for at, amount in sorted(holds.items()):
        if amount==0:
            continue
        if at>last:
            segments.append(dict(kind='source', source=last, output=cursor, frames=at-last))
            cursor += at-last
        segments.append(dict(kind='hold', source=max(0,at-1), output=cursor, frames=amount))
        cursor += amount
        last = at
    if last<n:
        segments.append(dict(kind='source', source=last, output=cursor, frames=n-last))
    ledger = dict(language=language, fps=str(fps), source_frames=n, output_frames=n+shift, width=w, height=h,
                  rate=RATE, cues=cues, segments=segments, source_has_audio=audio)
    return source, ledger, tracks, output_caps


def mix(source, plan, tracks, out):
    fps = F(plan['fps'])
    def sample(frame):
        return round(frame*RATE/fps)
    base = decode_audio(source,align=True) if plan['source_has_audio'] else np.zeros((0,2),'f4')
    full = np.zeros((sample(plan['output_frames']),2), 'f4')
    for seg in plan['segments']:
        o, i, count = seg['output'],seg['source'],seg['frames']
        target = full[sample(o):sample(o+count)]
        if seg['kind']=='source':
            block=base[sample(i):sample(i+count)]
            take=min(len(block),len(target))
            target[:take]=block[:take]
            if len(target)==take+1 and take:
                target[-1]=target[-2]
        else:
            # Eight-millisecond tails soften a held boundary without moving source dialogue.
            boundary=sample(0 if o==0 else i+1)
            ramp=min(384,len(target)//2)
            if boundary and ramp and boundary-1<len(base):
                target[:ramp]=np.linspace(1,0,ramp)[:,None]*base[boundary-1]
            if ramp and boundary<len(base):
                target[-ramp:]=np.linspace(0,1,ramp)[:,None]*base[boundary]
    for cue,voice in zip(plan['cues'],tracks):
        i=cue['output_start_sample']
        part=full[i:i+len(voice)]
        env=np.full(len(part),0.30,dtype='f4')
        fade=min(480,len(part)//2)
        if fade:
            env[:fade]=np.linspace(1,0.30,fade)
            env[-fade:]=np.linspace(0.30,1,fade)
        part *= env[:,None]
        part += voice
        peak=float(np.max(np.abs(part)))
        scale=min(1,0.96/max(peak,1e-12))
        part *= scale
        cue['mix_gain']=round(scale,7)
    peak=float(np.max(np.abs(full)))
    if peak>1.0001:
        raise ValueError(f'source audio exceeds full scale outside narration ({peak:.3f}); normalize the source')
    plan['peak_before_encoding']=round(peak,7)
    with wave.open(str(out),'wb') as stream:
        stream.setparams((2,2,RATE,0,'NONE','not compressed'))
        stream.writeframes(np.rint(np.clip(full,-1,1)*32767).astype('<i2').tobytes())


def render(source, plan, work):
    w,h = plan['width'],plan['height']
    decoder = [*FF,'-noautorotate','-i',str(source),'-map','0:v:0','-an','-fps_mode','passthrough',
               '-pix_fmt','yuv420p','-threads','1','-f','rawvideo','-']
    encoder = [*FF,'-f','rawvideo','-pixel_format','yuv420p','-video_size',f'{w}x{h}','-framerate',
               plan['fps'],'-i','pipe:0','-i',str(work/'mix.wav'),'-i',str(work/'captions.vtt'),
               '-map','0:v','-map','1:a','-map','2:s?','-c:v','libx264','-threads','2','-crf','16',
               '-preset','fast','-c:a','aac','-b:a','192k','-c:s','mov_text',
               '-metadata:s:a:0', 'title=Audio-described mix',
               '-metadata:s:a:0', f"language={plan['language']}",
               '-metadata:s:s:0', f"language={plan['language']}", '-movflags','+faststart',str(work/'described.mp4')]
    holds=Counter()
    for cue in plan['cues']:
        holds[cue['end_frame']]+=cue['hold_frames']
    with subprocess.Popen(decoder,stdout=subprocess.PIPE) as dec, subprocess.Popen(encoder,stdin=subprocess.PIPE) as enc:
        try:
            for index in range(plan['source_frames']):
                frame=dec.stdout.read(w*h*3//2)
                if len(frame)!=w*h*3//2:
                    raise ValueError(f'decoder stopped at frame {index}')
                if index==0:
                    for _ in range(holds[0]):
                        enc.stdin.write(frame)
                enc.stdin.write(frame)
                for _ in range(holds[index+1]):
                    enc.stdin.write(frame)
            enc.stdin.close()
            if dec.stdout.read(1) or dec.wait() or enc.wait():
                raise ValueError('encoded picture count or media process failed')
        finally:
            if dec.poll() is None:
                dec.kill()
            if enc.poll() is None:
                enc.kill()



def locate_frame(plan, index):
    """Explain a frame in a rendered edition using its absolute sample clock."""
    if not 0 <= index < plan['output_frames']:
        raise ValueError(f"output frame must be in [0,{plan['output_frames']})")
    fps, rate = F(plan['fps']), plan['rate']
    segment = next((row for row in plan['segments']
                    if row['output'] <= index < row['output'] + row['frames']), None)
    if segment is None:
        raise ValueError('timing map has no segment for this frame')
    source = segment['source']
    if segment['kind'] == 'source':
        source += index-segment['output']
    start = round(index*rate/fps)
    end = round((index+1)*rate/fps)
    voices = []
    for cue in plan['cues']:
        cue_start = cue['output_start_sample']
        overlap_start = max(start, cue_start)
        overlap_end = min(end, cue_start+cue['voice_samples'])
        if overlap_start < overlap_end:
            voices.append(dict(id=cue['id'], clip_samples=[overlap_start-cue_start, overlap_end-cue_start]))
    return dict(output_frame=index, output_seconds=str(index/fps), source_frame=source,
                source_seconds=str(source/fps), kind=segment['kind'], output_samples=[start,end], voices=voices)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    cmd=parser.add_subparsers(dest='action',required=True)
    for name in ('plan','render'):
        p=cmd.add_parser(name)
        p.add_argument('sheet',type=Path)
        if name=='render':
            p.add_argument('--out',type=Path,required=True,help='new edition directory')
    position=cmd.add_parser('locate',help='identify the source picture and active recording at one output frame')
    position.add_argument('timing',type=Path,help='rendered timing.json')
    position.add_argument('frame',type=int,help='zero-based output frame')
    args=parser.parse_args()
    try:
        if args.action == 'locate':
            result = locate_frame(json.loads(args.timing.read_text(encoding='utf-8')),args.frame)
            print(json.dumps(result,indent=2))
            return
        source,plan,tracks,captions=compile_sheet(args.sheet)
        if args.action=='plan':
            print(json.dumps(plan,indent=2))
            return
        if args.out.exists():
            raise ValueError('output directory already exists; choose a new edition path')
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent,prefix='.margin-choir-') as temp:
            work=Path(temp)/'edition'
            work.mkdir()
            write_vtt(work/'captions.vtt',captions)
            mix(source,plan,tracks,work/'mix.wav')
            render(source,plan,work)
            (work/'mix.wav').unlink()
            (work/'timing.json').write_text(json.dumps(plan,indent=2)+'\n',encoding='utf-8')
            work.rename(args.out)
        print(f"{args.out}: {plan['source_frames']} → {plan['output_frames']} frames")
    except (KeyError,TypeError,ValueError,OSError,subprocess.SubprocessError,ZeroDivisionError) as error:
        parser.exit(2,f'margin-choir: {error}\n')


if __name__ == '__main__':
    main()
