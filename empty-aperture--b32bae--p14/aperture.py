"""留一个空孔 • a small offline score compiler and listening desk."""
import argparse
import csv
from contextlib import contextmanager
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import wave

import numpy as np
from scipy.io import wavfile

from comparison import moved_score, write_pair
from engraving import disc, valves
from rotor import RATE, TICKS, centres, comparison_tone, period_ticks, render, timeline, validate


def pcm(signal):
    return np.rint(np.clip(signal, -1, 1) * 32767).astype(np.int16)


def score_from(path):
    score = json.loads(path.read_text(encoding='utf-8'))
    validate(score)
    return score


def tsv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        csv.writer(f, delimiter='\t', lineterminator='\n').writerows(rows)


def blind_pack(score, directory, seed):
    chosen = list(score['listening'])
    random.Random(seed).shuffle(chosen)
    rings = {r['id']: r for r in score['rings']}
    sounds = []
    for key in chosen:
        sound = comparison_tone(rings[key])
        middle = sound[RATE//4:RATE*5//4]
        sounds.append(sound / np.sqrt(np.mean(middle**2)))
    gain = min(10**(-18/20), 0.89 / max(np.max(np.abs(s)) for s in sounds))
    silence = np.zeros(RATE//2)
    montage = np.concatenate([part for sound in sounds for part in (gain * sound, silence)])
    path = directory / 'blind.wav'
    wavfile.write(path, RATE, pcm(montage))
    rate, decoded = wavfile.read(path)
    answers = [['片段','轨号','孔数','转动重复格数','几何周期_ms','几何重复_Hz','WAV最强峰_Hz','孔通过平均次数每秒']]
    card = [['片段','开始_s','结束_s','听到的音高或哼唱参照','音色与把握程度']]
    for index, key in enumerate(chosen):
        ring = rings[key]
        shift = period_ticks(ring)
        start = 2 * index
        stable = decoded[start * rate + rate//4:start * rate + 5*rate//4].astype(float)
        spectrum = np.abs(np.fft.rfft(stable - np.mean(stable)))
        peak = int(np.argmax(spectrum[1:]) + 1)  # one second -> 1 Hz per bin
        name = chr(65 + index)
        answers.append([name,key,len(centres(ring)),shift,round(100*shift/TICKS,6),
                        round(10*TICKS/shift,6),peak,len(centres(ring))*10])
        card.append([name, start, start+1.5, '', ''])
    tsv(directory / 'key.tsv', answers)
    tsv(directory / 'listener.tsv', card)


@contextmanager
def edition(target):
    if target.exists() or target.is_symlink():
        raise ValueError(f'输出目录已存在：{target}。请指定新的目录以保留原谱和听记。')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.aperture-', dir=target.parent) as scratch:
        stage = Path(scratch) / 'edition'
        stage.mkdir()
        yield stage
        stage.rename(target)


def compile_score(source, target, seed):
    score = score_from(source)
    saved_seed = score.get('listening_seed', 41)
    if type(saved_seed) is not int:
        raise ValueError('listening_seed 需要整数')
    seed = saved_seed if seed is None else seed
    with edition(target) as stage:
        album = render(score)
        wavfile.write(stage/'triptych.wav', RATE, pcm(album))
        (stage/'disc.svg').write_text(disc(score), encoding='utf-8')
        (stage/'valves.svg').write_text(valves(score), encoding='utf-8')
        if seed == saved_seed:
            shutil.copyfile(source, stage/'score.json')
        else:
            score['listening_seed'] = seed
            (stage/'score.json').write_text(json.dumps(score, ensure_ascii=False, indent=2) + '\n',
                                            encoding='utf-8')
        blind_pack(score, stage, seed)
        rows = [['乐段','起始帧','结束帧_不含','起始秒','结束秒','bpm']]
        spans, _ = timeline(score)
        for m, (_, start, end) in zip(score['movements'], spans):
            rows.append([m['title'],start,end,f'{start/RATE:.6f}',f'{end/RATE:.6f}',m['bpm']])
        tsv(stage/'cues.tsv', rows)
    print(f'{score["title"]}　{len(album)/RATE:.2f} 秒　{RATE} Hz / 立体声　→ {target}')


def compare(source, target, ring_id, movement):
    if source.is_dir():
        saved = json.loads((source/'comparison.json').read_text(encoding='utf-8'))['change']
        ring_id = saved['ring'] if ring_id is None else ring_id
        if movement is None:
            movement = (saved['group'], saved['hole'], saved['shift_ticks'])
        source = source/'before.json'
    if ring_id is None or movement is None:
        raise ValueError('从谱面开始时请指定 --ring 轨号 --move 组号 孔号 位移格数')
    score = score_from(source)
    changed, why = moved_score(score, ring_id, movement)
    with edition(target) as stage:
        write_pair(score, changed, why, stage)
    print(f"{ring_id} 第 {why['group']} 组第 {why['hole']} 孔　"
          f"{why['before_tick']} → {why['after_tick']} 格　A/B/A/B → {target}")


def play(directory, movement, blind, pair=False):
    executable = shutil.which('ffplay')
    if not executable:
        raise ValueError('命令行播放需要 FFplay。请用本机播放器打开输出目录中的 WAV。')
    name = 'pair.wav' if pair else ('blind.wav' if blind else 'triptych.wav')
    args = [executable, '-hide_banner', '-loglevel', 'error', '-autoexit', '-nodisp']
    if movement is not None:
        with (directory/'cues.tsv').open(encoding='utf-8') as f:
            cues = list(csv.reader(f, delimiter='\t'))[1:]
        if not 1 <= movement <= len(cues):
            raise ValueError('乐段编号超出范围')
        cue = cues[movement-1]
        args.extend(['-ss', cue[3], '-t', str((int(cue[2]) - int(cue[1])) / RATE)])
    path = directory/name
    try:
        with wave.open(str(path), 'rb') as audio:
            if audio.getsampwidth() != 2 or audio.getframerate() != RATE or audio.getnframes() < 1:
                raise ValueError('音频格式与导出的 48 kHz PCM16 不符')
            audio.setpos(audio.getnframes()-1)
            if len(audio.readframes(1)) != 2 * audio.getnchannels():
                raise ValueError('音频在最后一帧之前截断')
    except (wave.Error, EOFError) as exc:
        raise ValueError(f'无法解码 {path.name} 的 PCM WAV') from exc
    player = subprocess.run([*args, str(path)], capture_output=True, text=True)
    if player.returncode or player.stderr.strip():
        raise ValueError(f'播放失败 {path.name}：{player.stderr.strip() or player.returncode}')


def main():
    parser = argparse.ArgumentParser(description='留一个空孔 / 塞贝克声盘乐谱与盲听')
    commands = parser.add_subparsers(dest='command', required=True)
    make = commands.add_parser('render', help='从 JSON 编谱、制盘、生成音频和盲听卡')
    make.add_argument('score', type=Path)
    make.add_argument('out', type=Path)
    make.add_argument('--seed', type=int, help='覆盖谱中保存的盲听顺序种子（原谱默认 41）')
    pair = commands.add_parser('compare', help='仅挪一个孔，制成同条件试听和位置对照图')
    pair.add_argument('source', type=Path, help='原谱 JSON，或先前导出的对听目录')
    pair.add_argument('out', type=Path)
    pair.add_argument('--ring', help='谱中孔轨 id')
    pair.add_argument('--move', type=int, nargs=3, metavar=('GROUP','HOLE','TICKS'),
                      help='组号和组内孔号从 1 数；位移以半度格计，可为负数')
    listen = commands.add_parser('listen', help='使用 FFplay 播放已有音频')
    listen.add_argument('directory', type=Path)
    group = listen.add_mutually_exclusive_group()
    group.add_argument('--movement', type=int, help='从 1 开始的乐段编号')
    group.add_argument('--blind', action='store_true', help='只播放匿名稳态 RMS 匹配片段')
    group.add_argument('--pair', action='store_true', help='播放单孔比较的 A/B/A/B')
    key = commands.add_parser('reveal', help='打开已有音频的盲听对照表')
    key.add_argument('directory', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'render':
            compile_score(args.score, args.out, args.seed)
        elif args.command == 'compare':
            compare(args.source, args.out, args.ring, args.move)
        elif args.command == 'listen':
            play(args.directory, args.movement, args.blind, args.pair)
        else:
            print((args.directory/'key.tsv').read_text(encoding='utf-8'), end='')
    except (ValueError, TypeError, KeyError, IndexError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(2, f'无法完成：{error}\n')


if __name__ == '__main__':
    main()
