"""Sparse overlapping tile semi-gradient SARSA in the Mountain Car valley."""
import math

CONDITIONS = {"standard": (.0025, 0.), "steep": (.003, 0.),
              "drag": (.0025, .009), "headwind": (.003, .009)}
LIMIT = 200

def move(state, action, condition):
    x, v = state
    gravity, drag = CONDITIONS[condition]
    v = max(-.07, min(.07, v + (action - 1)*.001 - gravity*math.cos(3*x) - drag*v))
    x = max(-1.2, min(.6, x + v))
    return x, 0. if x == -1.2 and v < 0 else v

import csv
import json
import random
import statistics
from pathlib import Path

ACTIONS = ("左", "滑", "右")
STARTS = tuple(-.6 + (n+.5)*.2/24 for n in range(24))
VERSION = "sparse-sarsa-1"

def goal(s):
    return s[0] >= .5 and s[1] >= 0

def stream(seed, episode, name):
    return random.Random(f"{VERSION}|{seed}|{episode}|{name}")

def greedy(values):
    # Deterministic, documented tie order. Zero feedback always coasts.
    return max((1, 0, 2), key=values.__getitem__)

class Learner:
    def __init__(self, seed=11, layers=8, reward=-1):
        if type(seed) != int or type(layers) != int or not 1 <= layers <= 32 or reward not in (-1,0):
            raise ValueError("种子须为整数，层数范围 1–32，训练奖励只可为 -1 或 0")
        self.seed, self.layers, self.reward = seed, layers, reward
        self.history = []
        self.weights = {}

    def tiles(self, state):
        x, v = state
        px, pv = (x+1.2)*8/1.8, (v+.07)*8/.14
        return tuple(81*k + 9*math.floor(px+k/self.layers)
                     + math.floor(pv+((k*3)%self.layers)/self.layers)
                     for k in range(self.layers))

    def values(self, ids):
        a = b = c = 0.
        for i in ids:
            w = self.weights.get(i)
            if w:
                a += w[0]
                b += w[1]
                c += w[2]
        return (a,b,c)

    def explain(self, state):
        ids = self.tiles(state)
        q = self.values(ids)
        choice = greedy(q)
        winners = tuple(a for a, value in enumerate(q) if value == q[choice])
        if all(value == 0 for value in q):
            kind = "zero"
        elif len(winners) > 1:
            kind = "tie"
        else:
            kind = ("left", "coast", "right")[choice]
        return dict(values=q, action=choice, best=winners, kind=kind,
                    active=len(ids), recorded=sum(i in self.weights for i in ids))

    def update(self, ids, action, value, reward, next_value, terminal):
        delta = reward + (0. if terminal else next_value) - value
        for i in ids:
            self.weights.setdefault(i, [0.,0.,0.])[action] += .4/self.layers*delta
        return delta

    def train(self, count):
        for ep in range(len(self.history), len(self.history)+count):
            start = stream(self.seed,ep,"start").uniform(-.6,-.4)
            rng = stream(self.seed,ep,"explore")
            def pick(q):
                return rng.randrange(3) if rng.random() < .05 else greedy(q)
            s = (start,0.)
            ids = self.tiles(s)
            vals = self.values(ids)
            action = pick(vals)
            for t in range(1,LIMIT+1):
                # The chosen successor action carries over. Recompute current
                # value each turn since adjacent states can share features.
                current = self.values(ids)[action]
                s = move(s,action,"standard")
                done = goal(s)
                succ = self.tiles(s)
                vals = self.values(succ)
                nxt = pick(vals) if not done else 1
                self.update(ids,action,current,self.reward,vals[nxt],done)
                if done:
                    break
                ids, action = succ,nxt
            self.history.append(dict(episode=ep+1,start=start,steps=t,goal=done))

    def save(self, path):
        data = dict(format=VERSION,seed=self.seed,layers=self.layers,reward=self.reward,
                    config={"alpha":.4,"epsilon":.05,"gamma":1,"bins":8,"limit":LIMIT,
                            "training_condition":"standard","tie_order":[1,0,2]},
                    history=self.history,weights=self.weights)
        Path(path).write_text(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n")

    @classmethod
    def load(cls,path):
        d = json.loads(Path(path).read_text())
        if not isinstance(d,dict) or not {"format","config","seed","layers","reward","history","weights"} <= d.keys():
            raise ValueError("损坏的策略文件结构")
        if d["format"] != VERSION or d["config"] != {"alpha":.4,"epsilon":.05,"gamma":1,
               "bins":8,"limit":LIMIT,"training_condition":"standard","tie_order":[1,0,2]}:
            raise ValueError("未知策略版本或配置")
        obj = cls(d["seed"],d["layers"],d["reward"])
        obj.history = d["history"]
        if not isinstance(obj.history,list) or any(not isinstance(r,dict) or
              type(r.get("episode")) != int or r["episode"] != i+1 or
              type(r.get("start")) not in (float,int) or not -.6<=r["start"]<=-.4 or
              type(r.get("steps")) != int or not 1<=r["steps"]<=LIMIT or type(r.get("goal"))!=bool for i,r in enumerate(obj.history)):
            raise ValueError("损坏的训练记录")
        if not isinstance(d["weights"],dict):
            raise ValueError("损坏的瓦片权重容器")
        for key, w in d["weights"].items():
            if not key.isascii() or not key.isdecimal() or len(key)>4:
                raise ValueError("损坏的瓦片索引")
            i = int(key)
            if key != str(i) or not 0<=i<81*obj.layers or not isinstance(w,list) or len(w)!=3 or not all(
                    type(v) in (float,int) and abs(v) < float("inf") for v in w):
                raise ValueError("损坏的瓦片权重")
            obj.weights[i]=w
        return obj

def rollout(agent, start, condition="standard", rule="learned"):
    if not -1.2 <= start < .5:
        raise ValueError("起点应处于 [-1.2,0.5)")
    rows = []
    s = (start,0.)
    for t in range(1,LIMIT+1):
        q = agent.values(agent.tiles(s))
        action = greedy(q) if rule=="learned" else (0 if s[1]<0 else 2)
        after = move(s,action,condition)
        done = goal(after)
        rows.append(dict(step=t,x=s[0],v=s[1],left=q[0],coast=q[1],right=q[2],
                         action=action,next_x=after[0],next_v=after[1],
                         reward=-1,stop="goal" if done else ("limit" if t==LIMIT else "")))
        if done:
            break
        s = after
    return rows

def write_csv(path, rows):
    with Path(path).open("w", newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def summary(episodes):
    won = [r["steps"] for r in episodes if r["goal"]]
    lengths = sorted(r["steps"] for r in episodes)
    return dict(n=len(lengths),goals=len(won),truncated=len(lengths)-len(won),
                median_success=statistics.median(won) if won else "",
                p90_capped=lengths[math.ceil(.90*len(lengths))-1],
                mean_capped=round(statistics.mean(lengths),3))
