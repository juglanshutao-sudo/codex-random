"""Step-budgeted SARSA adaptation in the stronger-gravity, damped valley."""
import argparse
import json
import math
import os
from pathlib import Path
import random
import sys
import tempfile

from slope import LIMIT, VERSION, Learner, goal, greedy, move, rollout, write_csv

STUDY = "FDEEP-1B487F9B-P14-R1"
FORMAT = STUDY + "/checkpoint-1"
TARGET = "headwind"
EXAMPLES = Path(__file__).resolve().parent / "examples"


def stream(seed, episode, purpose):
    return random.Random(f"{STUDY}|{seed}|{episode}|{purpose}")


def episode_start(seed, episode):
    """The exact target start for one seed and zero-based episode, in both arms."""
    return stream(seed, episode, "start").uniform(-.6, -.4)


def prevent_source_overwrite(path):
    """An adaptation checkpoint or trace must never replace a V3 source policy."""
    if not path.is_file():
        return
    try:
        with path.open(encoding="utf-8") as f:
            archive = json.load(f)
    except (ValueError, UnicodeError):
        return
    if isinstance(archive, dict) and archive.get("format") == VERSION:
        raise ValueError("输出路径已有原训练策略，请另选文件")


def valid_number(value):
    return type(value) in (float, int) and math.isfinite(value)


class Adapter:
    """episode counts completed target episodes. state and action are ready to step."""

    @classmethod
    def start(cls, seed, init, source_dir=EXAMPLES):
        if type(seed) != int or init not in ("warm", "cold"):
            raise ValueError("种子须为整数，初始化须为 warm 或 cold")
        obj = cls()
        obj.init = init
        obj.learner = Learner(seed=seed)
        if init == "warm":
            # Learner.load creates fresh weight lists. Its source history is discarded.
            source = Learner.load(Path(source_dir) / f"SARSA.{seed}.json")
            if (source.seed, source.layers, source.reward) != (seed, obj.learner.layers, -1):
                raise ValueError("原策略的种子、八层瓦片或步奖励与配对实验不符")
            obj.learner.weights = source.weights
        obj.steps = 0
        obj.episode = 0
        obj._begin_episode()
        return obj

    def _begin_episode(self):
        seed = self.learner.seed
        self.start_x = episode_start(seed, self.episode)
        self.state = (self.start_x, 0.)
        self.episode_steps = 0
        self.rng = stream(seed, self.episode, "explore")
        self.action = self._choose(self.learner.values(self.learner.tiles(self.state)))

    def _choose(self, values):
        if self.rng.random() < .05:
            return self.rng.randrange(3)
        return greedy(values)

    def advance(self, steps):
        if type(steps) != int or steps < 0:
            raise ValueError("新增目标交互步数须为非负整数")
        m = self.learner
        for _ in range(steps):
            ids = m.tiles(self.state)
            current = m.values(ids)[self.action]
            successor = move(self.state, self.action, TARGET)
            terminal = goal(successor)
            next_value = 0.
            if not terminal:
                # The successor action is selected before the overlapping weights change.
                values = m.values(m.tiles(successor))
                next_action = self._choose(values)
                next_value = values[next_action]
            m.update(ids, self.action, current, -1, next_value, terminal)
            self.steps += 1
            self.episode_steps += 1
            if terminal or self.episode_steps == LIMIT:
                # A time-limit transition bootstrapped above, using the old episode.
                self.episode += 1
                m.history.append(dict(episode=self.episode, start=self.start_x,
                                      steps=self.episode_steps, goal=terminal))
                self._begin_episode()
            else:
                self.state, self.action = successor, next_action
        return self

    def save(self, path):
        path = Path(path)
        prevent_source_overwrite(path)
        archive = dict(format=FORMAT, condition=TARGET, init=self.init,
                       seed=self.learner.seed, layers=self.learner.layers,
                       steps=self.steps, episode=self.episode, episode_steps=self.episode_steps,
                       start_x=self.start_x, state=self.state, action=self.action,
                       rng_state=self.rng.getstate(), weights=self.learner.weights,
                       history=self.learner.history)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                             prefix="."+path.name+".", delete=False) as f:
                temporary = Path(f.name)
                json.dump(archive, f, separators=(",", ":"), sort_keys=True, allow_nan=False)
                f.write("\n")
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporary, path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    @classmethod
    def load(cls, path):
        try:
            with Path(path).open(encoding="utf-8") as f:
                data = json.load(f)
            return cls._restore(data)
        except (KeyError, TypeError, ValueError, OverflowError, IndexError) as exc:
            raise ValueError(f"无法读取迁移检查点：{exc}") from exc

    @classmethod
    def _restore(cls, d):
        if not isinstance(d, dict) or d.get("format") != FORMAT or d.get("condition") != TARGET:
            raise ValueError("格式或训练环境不匹配")
        seed = d["seed"]
        if type(seed) != int or d["init"] not in ("warm", "cold") or type(d["layers"]) != int or d["layers"] != 8:
            raise ValueError("种子、初始化或瓦片配置无效")
        obj = cls()
        obj.init = d["init"]
        obj.learner = Learner(seed=seed, layers=d["layers"])
        obj.steps, obj.episode, obj.episode_steps = d["steps"], d["episode"], d["episode_steps"]
        if any(type(v) != int or v < 0 for v in (obj.steps, obj.episode, obj.episode_steps)) or obj.episode_steps >= LIMIT:
            raise ValueError("回合预算无效")
        history = d["history"]
        if not isinstance(history, list) or len(history) != obj.episode:
            raise ValueError("目标回合记录缺失")
        for i, r in enumerate(history):
            if (not isinstance(r, dict) or type(r["episode"]) != int or r["episode"] != i+1
                    or r["start"] != episode_start(seed, i) or type(r["steps"]) != int
                    or not 1 <= r["steps"] <= LIMIT or type(r["goal"]) != bool
                    or (not r["goal"] and r["steps"] != LIMIT)):
                raise ValueError("目标回合记录无效")
        if sum(r["steps"] for r in history) + obj.episode_steps != obj.steps:
            raise ValueError("目标步总数与回合记录不符")
        obj.learner.history = history
        obj.start_x = d["start_x"]
        if obj.start_x != episode_start(seed, obj.episode):
            raise ValueError("当前回合起点不匹配")
        state, action = d["state"], d["action"]
        if (not isinstance(state, list) or len(state) != 2 or not all(valid_number(v) for v in state)
                or not -1.2 <= state[0] <= .6 or not -.07 <= state[1] <= .07 or goal(state)
                or (obj.episode_steps == 0 and state != [obj.start_x, 0.])):
            raise ValueError("当前山谷状态无效")
        if type(action) != int or action not in (0, 1, 2):
            raise ValueError("待执行动作无效")
        obj.state, obj.action = tuple(state), action
        weights = d["weights"]
        if not isinstance(weights, dict):
            raise ValueError("权重须为瓦片字典")
        for key, values in weights.items():
            i = int(key)
            if (key != str(i) or not 0 <= i < 81*obj.learner.layers or not isinstance(values,list)
                    or len(values) != 3 or not all(valid_number(v) for v in values)):
                raise ValueError("瓦片索引或权重无效")
            obj.learner.weights[i] = values
        version, vector, gaussian = d["rng_state"]
        if (version != 3 or gaussian is not None or not isinstance(vector, list) or len(vector) != 625
                or any(type(v) != int or not 0 <= v < 2**32 for v in vector)
                or not 0 <= vector[-1] <= 624):
            raise ValueError("探索随机流无效")
        obj.rng = random.Random(0)
        obj.rng.setstate((version, tuple(vector), gaussian))
        return obj


def main():
    parser = argparse.ArgumentParser(description="按目标交互步迁移训练并从检查点回放")
    commands = parser.add_subparsers(dest="command", required=True)
    train = commands.add_parser("train", help="新建暖启动或冷启动的目标训练")
    train.add_argument("--seed", required=True, type=int)
    train.add_argument("--init", required=True, choices=("warm", "cold"))
    train.add_argument("--source-dir", type=Path, default=EXAMPLES)
    resume = commands.add_parser("resume", help="恢复当前状态，增加给定步数")
    resume.add_argument("checkpoint", type=Path)
    for cmd in (train, resume):
        cmd.add_argument("--steps", required=True, type=int)
        cmd.add_argument("--out", required=True, type=Path)
    trace = commands.add_parser("trace", help="按贪心策略回放阻力山谷的一局")
    trace.add_argument("checkpoint", type=Path)
    trace.add_argument("--start", required=True, type=float)
    trace.add_argument("--csv", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "train":
        adapter = Adapter.start(args.seed, args.init, args.source_dir)
    else:
        adapter = Adapter.load(args.checkpoint)
    if args.command == "trace":
        if args.csv.resolve() == args.checkpoint.resolve():
            raise ValueError("轨迹输出与迁移检查点须为不同文件")
        prevent_source_overwrite(args.csv)
        rows = rollout(adapter.learner, args.start, TARGET)
        write_csv(args.csv, rows)
        print(f"已写 {len(rows)} 步，结束原因 {rows[-1]['stop']}")
    else:
        adapter.advance(args.steps).save(args.out)
        print(f"目标交互 {adapter.steps} 步，已完成 {adapter.episode} 回合，当前回合 {adapter.episode_steps} 步")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.exit(f"无法运行：{exc}")
