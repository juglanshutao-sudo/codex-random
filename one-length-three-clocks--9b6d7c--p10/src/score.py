"""Read the human-editable 48-bar time score. Times are integer sample frames."""
from dataclasses import dataclass
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
RATE = 24000
TITLES = ['剪刀', '折尺', '踏板']
SLUGS = ['scissors','rule','treadle']
PHRASE = {
    1: '亮刃，留出木尺的位置', 3: '木尺从第二拍开口', 5: '第一次听到脚步',
    8: '踏板抢在小节线前', 9: '剪刀停手，尺开始三等分', 10: '剪刀在后半小节探入',
    13: '听尺：两慢拍分作三击', 14: '保住尺的间隔',
    15: '尺间隔成了新的一拍', 16: '剪刀在拍后轻试两口',
    21: '脚暂离踏板', 22: '踏板抢在小节线前', 23: '木尺独自补完句子',
    27: '木尺停手', 28: '在最后半拍把尺弹开', 29: '布向前送，渐强',
    33: '剪刀把快拍亮出来', 36: '脚在三快拍中落两次',
    37: '脚跨过小节线，持续等距', 38: '木尺悬住；跟脚走',
    39: '脚的间隔变回一慢拍', 40: '剪刀从拍后回来',
    41: '照开头的手势', 45: '收窄动作', 47: '各自收手', 48: '第四拍用掌合桌板，听余振'
}

@dataclass(frozen=True)
class Hit:
    bar: int
    lane: int
    tick: int
    mark: str

    @property
    def frame(self):
        return start_frame(self.bar) + self.tick * (RATE*60//bpm(self.bar)//6)

def bpm(bar):
    return 120 if 15 <= bar <= 38 else 80

def start_frame(bar):
    if bar <= 15:
        return (bar-1)*3*RATE
    if bar <= 39:
        return (42+(bar-15)*2)*RATE
    return (90+(bar-39)*3)*RATE

def read_score(path=ROOT/'input/chart.txt'):
    bars = []
    for line in path.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        number = len(bars)+1
        lanes = line.split('|')
        if len(lanes)!=3:
            raise ValueError(f'bar {number} requires three voices')
        hits = []
        for lane, phrase in enumerate(lanes):
            if phrase.strip() == '-':
                continue
            tokens = phrase.split()
            if not tokens:
                raise ValueError(f'bar {number} has an empty voice; write - for rest')
            previous = -1
            for token in tokens:
                m = re.fullmatch(r'(\d+)([.+!]?)', token)
                if not m or not previous < int(m[1]) < 24:
                    raise ValueError(f'bar {number} has invalid or unordered tick {token}')
                tick, mark = int(m[1]), m[2]
                if mark=='!' and lane!=2:
                    raise ValueError('table closure belongs to the treadle part')
                hits.append(Hit(number, lane, tick, mark))
                previous = tick
        bars.append(hits)
    if len(bars)!=48:
        raise ValueError(f'expected 48 bars, got {len(bars)}')
    return bars
