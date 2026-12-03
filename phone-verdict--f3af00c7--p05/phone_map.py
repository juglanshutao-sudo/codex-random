"""Explicit, one-pass, side-specific label equivalences."""
from collections import Counter
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from pathlib import Path

from grid_io import GridError


def unique_object(entries):
    result = {}
    for key,value in entries:
        if key in result:
            raise GridError(f'映射文件的键重复 {key!r}')
        result[key] = value
    return result


@dataclass
class PhoneMap:
    rules: dict
    source: Path
    raw: bytes

    @classmethod
    def read(cls, path):
        path = Path(path)
        raw = path.read_bytes()
        try:
            rules = json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique_object)
            if not isinstance(rules,dict) or set(rules)-{'reference','candidate'}:
                raise GridError('顶层只能包含 reference 或 candidate 映射对象')
            count = 0
            for side,words in rules.items():
                if not isinstance(words,dict):
                    raise GridError(f'{side} 应为原标签到比较标签的对象')
                for label,target in words.items():
                    if not isinstance(target,str):
                        raise GridError(f'{side} {label!r} 的目标必须为字符串')
                    label.encode('utf-8')
                    target.encode('utf-8')
                count += len(words)
            if not count:
                raise GridError('文件至少需要一条映射')
        except ValueError as exc:
            raise GridError(f'{path.name} — 无效音素映射：{exc}') from exc
        return cls(rules,path,raw)

    def apply(self, items, side):
        words = self.rules.get(side,{})
        return tuple(replace(x,label=words[x.label]) if x.label in words else x for x in items)

    def archive(self, ref, cand, directory):
        (directory/'label-map.json').write_bytes(self.raw)
        used = []
        for side,items in (('reference',ref),('candidate',cand)):
            counts = Counter(x.label for x in items)
            for label,target in self.rules.get(side,{}).items():
                used.append(dict(side=side,source=label,target=target,intervals=counts[label]))
        return dict(mode='explicit',source_name=self.source.name,copy='label-map.json',
                    sha256=sha256(self.raw).hexdigest(),rules=used)
