"""A journal stores input tapes, never trusted coordinates or won flags."""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from ecology import Room, tick

BASE = Path(__file__).resolve().parent
ROOMS = [Room(r) for r in json.loads((BASE/'rooms.json').read_text())]
IDS = [r.id for r in ROOMS]
FORMAT = 'echo-conservatory/1'


class Journal:
    def __init__(self, start=0):
        self.start = self.idx = start
        self.tapes = [[]]
        self.states = [self.room.initial]

    @property
    def room(self):
        return ROOMS[self.idx]

    @property
    def state(self):
        return self.states[-1]

    def apply(self, action):
        event = tick(self.room, self.state, action)
        self.tapes[-1].append(action)
        self.states.append(event.state)
        return event

    def undo(self):
        if len(self.states) < 2:
            raise ValueError('At the entrance. There is no beat to undo.')
        self.states.pop()
        return self.tapes[-1].pop()

    def restart(self):
        self.states = [self.room.initial]
        self.tapes[-1] = []

    def advance(self):
        if self.room.status(self.state) != 'restored':
            raise ValueError('Guide both creatures home before entering the next room.')
        if self.idx == len(ROOMS)-1:
            raise ValueError('This is the final chamber.')
        self.idx += 1
        self.states = [self.room.initial]
        self.tapes.append([])

    def record(self):
        return dict(format=FORMAT, start=IDS[self.start], tapes=self.tapes)

    def save(self, path):
        path = Path(path)
        tmp = None
        try:
            with NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
                tmp = f.name
                json.dump(self.record(), f, indent=2)
                f.write('\n')
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
        finally:
            if tmp:
                Path(tmp).unlink(missing_ok=True)

    @classmethod
    def load(cls, path, on_event=None):
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        if (type(data) is not dict or data.get('format') != FORMAT
                or data.get('start') not in IDS or type(data.get('tapes')) is not list):
            raise ValueError('Unrecognized journal format.')
        j = cls(IDS.index(data['start']))
        if not 1 <= len(data['tapes']) <= len(ROOMS)-j.start:
            raise ValueError('Invalid room count in journal.')
        for i, tape in enumerate(data['tapes']):
            if i:
                j.advance()
            if type(tape) is not list or len(tape) > j.room.initial.beats:
                raise ValueError('Invalid beat list in journal.')
            for action in tape:
                if type(action) is not str:
                    raise ValueError('Unknown action in journal.')
                event = j.apply(action)
                if on_event:
                    on_event(j, action, event)
        return j
