"""留一个空孔 • a small offline score compiler and listening desk."""
import argparse
import csv
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from scipy.io import wavfile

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


def compile_score(source, target, seed):
    score = score_from(source)
    if target.exists() or target.is_symlink():
        raise ValueError(f'输出目录已存在：{target}。请指定新的目录以保留原谱和听记。')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.aperture-', dir=target.parent) as scratch:
        stage = Path(scratch) / 'edition'
        stage.mkdir()
        album = render(score)
        wavfile.write(stage/'triptych.wav', RATE, pcm(album))
        (stage/'disc.svg').write_text(disc(score), encoding='utf-8')
        (stage/'valves.svg').write_text(valves(score), encoding='utf-8')
        shutil.copyfile(source, stage/'score.json')
        blind_pack(score, stage, seed)
        rows = [['乐段','起始帧','结束帧_不含','起始秒','结束秒','bpm']]
        spans, _ = timeline(score)
        for m, (_, start, end) in zip(score['movements'], spans):
            rows.append([m['title'],start,end,f'{start/RATE:.6f}',f'{end/RATE:.6f}',m['bpm']])
        tsv(stage/'cues.tsv', rows)
        stage.rename(target)
    print(f'{score["title"]}　{len(album)/RATE:.2f} 秒　{RATE} Hz / 立体声　→ {target}')


def play(directory, movement, blind):
    executable = shutil.which('ffplay')
    if not executable:
        raise ValueError('命令行播放需要 FFplay。请用本机播放器打开输出目录中的 WAV。')
    name = 'blind.wav' if blind else 'triptych.wav'
    args = [executable, '-hide_banner', '-loglevel', 'error', '-autoexit', '-nodisp']
    if movement is not None:
        with (directory/'cues.tsv').open(encoding='utf-8') as f:
            cues = list(csv.reader(f, delimiter='\t'))[1:]
        if not 1 <= movement <= len(cues):
            raise ValueError('乐段编号超出范围')
        cue = cues[movement-1]
        args.extend(['-ss', cue[3], '-t', str((int(cue[2]) - int(cue[1])) / RATE)])
    subprocess.run([*args, str(directory/name)], check=True)


def main():
    parser = argparse.ArgumentParser(description='留一个空孔 / 塞贝克声盘乐谱与盲听')
    commands = parser.add_subparsers(dest='command', required=True)
    make = commands.add_parser('render', help='从 JSON 编谱、制盘、生成音频和盲听卡')
    make.add_argument('score', type=Path)
    make.add_argument('out', type=Path)
    make.add_argument('--seed', type=int, default=41, help='盲听顺序随机种子')
    listen = commands.add_parser('listen', help='使用 FFplay 播放已有音频')
    listen.add_argument('directory', type=Path)
    group = listen.add_mutually_exclusive_group()
    group.add_argument('--movement', type=int, help='从 1 开始的乐段编号')
    group.add_argument('--blind', action='store_true', help='只播放匿名稳态 RMS 匹配片段')
    key = commands.add_parser('reveal', help='打开已有音频的盲听对照表')
    key.add_argument('directory', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'render':
            compile_score(args.score, args.out, args.seed)
        elif args.command == 'listen':
            play(args.directory, args.movement, args.blind)
        else:
            print((args.directory/'key.tsv').read_text(encoding='utf-8'), end='')
    except (ValueError, TypeError, KeyError, IndexError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(2, f'无法完成：{error}\n')


if __name__ == '__main__':
    main()
