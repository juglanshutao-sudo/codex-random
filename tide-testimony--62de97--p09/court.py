"""潮汐档案庭 — a finite-model testimony game. Python 3.10+, standard library."""
import argparse
import itertools
import json
import os
import random
import shlex
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

EVENTS = [
    ("收灯", "雾笛停后，守塔人把最后一盏引航灯收进铜柜。"),
    ("封仓", "仓门上的蜡封压成一枚完整的海燕。"),
    ("离渡", "渡船松开后缆，离了石阶。"),
    ("落槌", "鱼行敲下最后一次槌声，收走账牌。"),
    ("送信", "自行车铃响了两下，夜班邮袋抵达。"),
]
PEOPLE = [("顾灯", "守塔人", "我在铜柜旁把手套晾干，声音隔着雾还是很清楚。"),
          ("孟葵", "仓吏", "蜡还热着，我一直在装卸台上。"),
          ("阿渠", "摆渡人", "渡口的钟走的是港务局的表，我出门时对过。"),
          ("辛禾", "记账员", "收市后我没急着回家，沿石阶走了一阵。")]
DOCS = ["堆场巡更条", "缆桩记录纸", "海关骑缝簿", "钟楼听写稿", "雾港交班单", "渡务副本", "码头值更簿", "报时校对卡"]
STORIES = [("潮印", "一枚引航铜印失踪。失物尚未寻回，先决定哪条港口笔录必须撤回。"),
           ("空袋", "退潮后才发现邮袋是空的。谁的时间笔录经不起核对？"),
           ("缺页", "昨夜的账簿少了一页。书记员须在开航前校正案卷。")]


@dataclass(frozen=True)
class Fact:
    a: int
    op: str
    b: int

    def holds(self, times):
        if self.op == "before":
            return times[self.a] < times[self.b]
        if self.op == "next":
            return times[self.a]+1 == times[self.b]
        if self.op == "at":
            return times[self.a] == self.b
        return times[self.a] != self.b

    def words(self, names):
        event = names[self.a]
        if self.op == "before":
            return f"「{event}」早于「{names[self.b]}」。"
        if self.op == "next":
            return f"「{event}」的下一响就是「{names[self.b]}」。"
        return f"「{event}」{'发生在' if self.op == 'at' else '没有发生在'}第 {self.b+1} 响钟。"


def universe(n):
    return list(itertools.permutations(range(n)))


def possible(worlds, facts):
    return [w for w in worlds if all(f.holds(w) for f in facts)]


def generate(seed, stage):
    rng = random.Random(f"Tide Court 1/{seed}/{stage}")
    n = 4 if stage == 1 else 5
    story = STORIES[stage-1]
    events = rng.sample(EVENTS, n)
    worlds = universe(n)
    actual = rng.choice(worlds)
    facts = [Fact(a, op, b) for a in range(n) for b in range(n)
             for op in ("before", "next", "at", "not") if a != b or op in ("at", "not")]
    # Bit i represents a full possible harbour timeline. Intersection is conjunction.
    masks = {f: sum(1 << i for i, w in enumerate(worlds) if f.holds(w)) for f in facts}
    true = [f for f in facts if f.holds(actual)]
    false = [f for f in facts if not f.holds(actual)]
    goal = (2, 2, 3)[stage-1]
    # Construct a guaranteed transitive certificate using an actual-chain of goal links.
    ordered = sorted(range(n),key=actual.__getitem__)
    start = rng.randrange(n-goal)
    chain = ordered[start:start+goal+1]
    records = [Fact(a, "before", b) for a,b in zip(chain, chain[1:])]
    lie = Fact(chain[-1], "before", chain[0])
    # Sometimes use exclusion instead of reversed order. The chain restricts latest/earliest slots.
    candidates = [f for f in false if all(
        possible(worlds, list(c)+[f]) for c in itertools.combinations(records, goal-1))
        and not possible(worlds,records+[f])]
    lie = rng.choice(candidates)
    # Distractors remain true and cannot shorten the intended certificate.
    rng.shuffle(true)
    for f in true:
        if len(records) == 3+stage: break
        if f in records: continue
        trial = records+[f]
        if all(intersection(c,masks,masks[lie]) for c in itertools.combinations(trial,goal-1)):
            records.append(f)
    rng.shuffle(records)
    truth = [f for f in true if f not in records]
    claims = rng.sample(truth,7)+[lie]
    rng.shuffle(claims)
    return dict(events=events, worlds=worlds, records=records, claims=claims, story=story,
                docs=rng.sample(DOCS,len(records)), stage=stage, goal=goal)


def intersection(facts,masks,mask):
    for f in facts: mask &= masks[f]
    return mask


def itinerary(case, world):
    return " → ".join(case["events"][i][0] for i in sorted(range(len(world)),key=world.__getitem__))


def claim_id(i):
    return f"W{i//2+1}.{'AB'[i%2]}"


def help_text():
    return "ask W1 询问证人 | read R1 调卷 | board 查看笔记 | file W1.A R2 R3 举证\nindex 卷宗索引 | review 判后复核 | next 下一案 | save 路径 存档 | help 命令 | quit 离庭"


class Hearing:
    def __init__(self, seed):
        self.seed = seed
        self.stage = 1
        self.log = []
        self.scores = []
        self.open_case()

    def open_case(self):
        self.case = generate(self.seed,self.stage)
        self.asked = set()
        self.read = set()
        self.verdict = None

    def opening(self):
        c = self.case
        events = "、".join(e[0] for e in c["events"])
        witnesses = "　".join(f"W{i+1} {name}（{job}）" for i,(name,job,_) in enumerate(PEOPLE))
        docs = "　".join(f"R{i+1} {doc}" for i,doc in enumerate(c["docs"]))
        return (f"\n潮汐档案庭　案 {self.stage}/3 · {c['story'][0]}　种子 {self.seed}\n{c['story'][1]}\n"
                f"昨夜每响钟恰发生一件事，每件只发生一次：{events}。\n卷宗全部可信，八句口供中恰有一句可以被卷宗排除。"
                f"请举出最少且充分的记录；少调卷和少传唤可获评语。\n{witnesses}\n{docs}\n{help_text()}")

    def witness(self,i):
        who,job,line=PEOPLE[i]
        claims=self.case["claims"]
        names=[e[0] for e in self.case["events"]]
        return f"{who}（{job}）：{line}\n"+"\n".join(
            f"{claim_id(j)}  {claims[j].words(names)}" for j in (2*i,2*i+1))

    def record(self,i):
        names=[e[0] for e in self.case["events"]]
        return f"R{i+1} {self.case['docs'][i]}　{self.case['records'][i].words(names)}"

    def record_index(self):
        names = [e[0] for e in self.case["events"]]
        lines = ["卷宗索引 · 只列涉及的事项，调阅后才能作为证据。"]
        for i, fact in enumerate(self.case["records"]):
            if fact.op in ("before", "next"):
                topics = sorted((names[fact.a], names[fact.b]))
                description = "两事顺序 · " + "、".join(topics)
            else:
                description = "单事钟点 · " + names[fact.a]
            lines.append(f"R{i+1} {self.case['docs'][i]}　{description}")
        return "\n".join(lines)

    def review(self):
        if not self.verdict:
            return "本案尚未宣判，复核须在举证结束后查阅。"
        c = self.case
        records = c["records"]
        for i, claim in enumerate(c["claims"]):
            with_claim = possible(c["worlds"], [claim])
            if not possible(with_claim, records):
                break
        else:
            raise RuntimeError("case has no refutable statement")
        for size in range(1, len(records)+1):
            certificate = next((ids for ids in itertools.combinations(range(len(records)), size)
                                if not possible(with_claim, [records[j] for j in ids])), None)
            if certificate is not None:
                break
        names = [e[0] for e in c["events"]]
        lines = [f"判后复核 · 应撤回 {claim_id(i)}　{claim.words(names)}",
                 f"一组最短证据（{len(certificate)} 份）"]
        lines.extend(self.record(j) for j in certificate)
        lines.append("这组卷宗加上该证词，可行钟序为零。逐份撤去一卷：")
        for j in certificate:
            remaining = [records[k] for k in certificate if k != j]
            witness = possible(with_claim, remaining)[0]
            lines.append(f"撤去 R{j+1}，其余所列卷宗与证词容许：" + itinerary(c, witness))
        return "\n".join(lines)

    def act(self, command):
        try:
            parts=shlex.split(command)
        except ValueError:
            return "命令引号未闭合。"
        if not parts: return ""
        op,*args=parts
        op=op.lower()
        args=[v.upper() for v in args]
        choices={f"W{i+1}":i for i in range(4)}
        docs={f"R{i+1}":i for i in range(len(self.case['records']))}
        statements={claim_id(i):i for i in range(8)}
        if op=="review" and not args: return self.review()
        if op=="index" and not args: return self.record_index()
        if op=="help": return help_text()
        if op=="board":
            return self.opening()+"\n"+"\n".join([self.witness(i) for i in sorted(self.asked)]+[
                self.record(i) for i in sorted(self.read)]+([self.verdict] if self.verdict else []))
        if op=="next" and not args:
            if not self.verdict:return "本案尚未宣判。"
            if self.stage>=3:return self.ending()
            self.stage+=1
            self.open_case()
            self.log.append(command)
            return self.opening()
        if self.verdict:return "本案已封卷。board 查阅、review 复核或 next 继续。"
        if op=="ask" and len(args)==1 and args[0] in choices:
            i=choices[args[0]]
            self.asked.add(i)
            answer=self.witness(i)
        elif op=="read" and len(args)==1 and args[0] in docs:
            i=docs[args[0]]
            self.read.add(i)
            answer=self.record(i)
        elif op=="file" and len(args)>=2 and args[0] in statements and all(v in docs for v in args[1:]):
            i=statements[args[0]]
            indices=[docs[v] for v in args[1:]]
            if len(set(indices))!=len(indices):return "同一记录只能列举一次。"
            if i//2 not in self.asked or not set(indices)<=self.read:return "须先传唤该证人并调阅引用的每份卷宗。"
            answer=self.judge(i,indices)
        else:return "命令或编号无效。"+help_text()
        self.log.append(command)
        return answer

    def judge(self, i, indices):
        c=self.case
        facts=[c["records"][j] for j in indices]
        claim=c["claims"][i]
        compatible=possible(c["worlds"], facts+[claim])
        if compatible:
            compatible_all=possible(c["worlds"], c["records"]+[claim])
            result="驳回：全卷允许该证言。" if compatible_all else "证据不足：提交的记录仍允许该证言。"
            self.verdict=result+" 可行钟序："+itinerary(c,(compatible_all or compatible)[0])
            score=0
        else:
            minimal=len(indices)==c["goal"]
            score=1+int(minimal)+int(minimal and len(self.asked)+len(self.read)<=7)
            self.verdict=f"撤回 {claim_id(i)}。引用卷宗允许 {len(possible(c['worlds'],facts))} 种钟序，加入该证言后剩 0 种。"
            self.verdict+=" 已达最短证据链。" if minimal else " 成立，但卷宗可以精简。"
        self.scores.append(score)
        self.verdict+=f" 本案 {score}/3 印。"
        return self.verdict+("\n"+self.ending() if self.stage==3 else "\n输入 review 复核或 next 开新案。")

    def ending(self):
        s=sum(self.scores)
        return f"三案结卷 · {s}/9 印。"+("潮退灯明，副本可以发往外港。" if s>=6 else "风仍在门缝里响。书记员留下案卷供你重审。")


def save(game,path):
    path=Path(path)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf8",dir=path.parent,delete=False) as out:
        tmp=out.name
        try:json.dump(dict(version=1,seed=game.seed,actions=game.log),out,ensure_ascii=False)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
    try:os.replace(tmp,path)
    finally:Path(tmp).unlink(missing_ok=True)


def restore(path):
    data=json.loads(Path(path).read_text(encoding="utf8"))
    if not isinstance(data,dict) or data.get("version")!=1 or type(data.get("seed"))!=int or not isinstance(data.get("actions"),list):
        raise ValueError("无效的案卷存档")
    g=Hearing(data["seed"])
    for cmd in data["actions"]:
        if not isinstance(cmd,str):raise ValueError("无效的案卷命令")
        old=len(g.log)
        g.act(cmd)
        if len(g.log)!=old+1:raise ValueError("存档内有无效状态转换")
    return g


def main():
    p=argparse.ArgumentParser(description="潮汐档案庭 · 终端推理游戏")
    group=p.add_mutually_exclusive_group()
    group.add_argument("--seed",type=int,default=7)
    group.add_argument("--load",metavar="FILE")
    a=p.parse_args()
    try: g=restore(a.load) if a.load else Hearing(a.seed)
    except (OSError,ValueError) as e:p.exit(2,f"读取失败：{e}\n")
    print(g.act("board") if a.load else g.opening())
    for line in sys.stdin:
        cmd=line.strip()
        if cmd.lower()=="quit":break
        if cmd.lower().startswith("save "):
            try:
                bits=shlex.split(cmd)
                if len(bits)!=2:raise ValueError("save 仅接受一个路径")
                save(g,bits[1])
                print("已封存审理进度。")
            except (ValueError,OSError) as e:print(f"保存失败：{e}")
        else:print(g.act(cmd),flush=True)

if __name__=="__main__":main()
