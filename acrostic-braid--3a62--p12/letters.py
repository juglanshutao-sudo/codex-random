"""双岸书简 · an offline double-acrostic authoring desk."""
import argparse
from contextlib import contextmanager
from copy import deepcopy
import fcntl
import json
import os
from pathlib import Path
import sys
import tempfile

from braid import DraftError, check, compose, domains, marker, require, validate, witness

EXAMPLES=Path(__file__).parent/"examples"


def pretty(value):
    return json.dumps(value,ensure_ascii=False,indent=2)+"\n"


@contextmanager
def lock_directory(path):
    fd=os.open(path,os.O_RDONLY)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def read(path):
    def unique_keys(pairs):
        fields={}
        for key,value in pairs:
            if key in fields:
                raise DraftError(f"JSON 键「{key}」重复，请只保留一个明确的值")
            fields[key]=value
        return fields
    d=json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique_keys)
    validate(d)
    return d


def save(path,d):
    validate(d)
    with tempfile.NamedTemporaryFile("w",encoding="utf8",dir=path.parent,delete=False) as tmp:
        name=Path(tmp.name)
        try:
            tmp.write(pretty(d))
            tmp.flush()
            os.fsync(tmp.fileno())
        except BaseException:
            name.unlink(missing_ok=True)
            raise
    try:
        name.replace(path)
    finally:
        name.unlink(missing_ok=True)


class Infeasible(DraftError):
    pass


def arrange(d):
    validate(d)
    solution=compose(d)
    if solution is None:
        raise Infeasible(pretty(witness(d)).rstrip())
    return check(d,solution)


def show(d,proof):
    lines=[d["title"],d["address"],""]
    lines.extend(r["text"] for r in proof["lines"])
    return "\n".join(lines+["",d["signature"],"",f"首岸 ↓ {proof['head']}    尾岸 ↓ {proof['tail']}"])


def edit(d,args):
    act=args.action
    if hasattr(args,"row"):
        require(1<=args.row<=len(d["head"]),"行号超出范围")
        pos=str(args.row)
    if act=="messages":
        n=len(args.head)
        require(not any(int(k)>n for k in d["locks"]),"缩短暗句前请先解开超出新篇幅的锁")
        d.update(head=args.head,tail=args.tail,chosen=(d["chosen"]+[None]*n)[:n])
    elif act=="write":
        record=dict(id=args.id,text=args.text,image=args.image,tags=args.tags)
        index=next((i for i,x in enumerate(d["bank"]) if x["id"]==args.id),len(d["bank"]))
        d["bank"][index:index+1]=[record]
    elif act=="budget":
        marker(args.tag,"预算意群",16)
        if args.cap=="off":
            d["budgets"].pop(args.tag,None)
        else:
            try:
                d["budgets"][args.tag]=int(args.cap)
            except ValueError:
                raise DraftError("意群预算使用整数或 off")
    elif act=="unpin":
        d["locks"].pop(pos,None)
    elif act=="meta":
        for key in ("title","address","signature"):
            if getattr(args,key) is not None:
                d[key]=getattr(args,key)
    else:
        return False
    validate(d)
    return True


def parser():
    p=argparse.ArgumentParser(description="双岸书简 · 离线双藏诗写作工具")
    s=p.add_subparsers(dest="action",required=True)
    def command(name,desc):
        c=s.add_parser(name,help=desc,description=desc)
        c.add_argument("draft",type=Path,help="UTF-8 创作 JSON")
        return c
    c=command("new","从三封原信之一新建可改稿的副本")
    c.add_argument("--from",dest="example",choices=("south-bank","crossing","after-water","blank"),default="south-bank")
    c.add_argument("--head",help="空白信笺首岸暗句")
    c.add_argument("--tail",help="空白信笺尾岸暗句")
    command("show","重开并排出当前可行诗稿")
    command("solve","排诗并保存当前选行")
    c=command("options","列出此行候选、可行性及连带变动")
    c.add_argument("row",type=int)
    for cmd,desc in (("choose","选择词行并保存最少改动的全诗"),("pin","锁住词行并保存全诗")):
        c=command(cmd,desc)
        c.add_argument("row",type=int)
        c.add_argument("id",help="词行 ID")
    c=command("unpin","解除该行的锁")
    c.add_argument("row",type=int)
    c=command("write","新增或改写同 ID 词行；允许保存未完成的草稿")
    for key in ("id","text","image"):
        c.add_argument(key)
    c.add_argument("tags",nargs="*")
    c=command("messages","改写两道暗句；允许保存未完成的草稿")
    c.add_argument("head")
    c.add_argument("tail")
    c=command("budget","为意群设全诗上限；off 移除上限")
    c.add_argument("tag")
    c.add_argument("cap")
    c=command("meta","改写标题、收件说明或落款")
    for key in ("title","address","signature"):
        c.add_argument("--"+key)
    c=command("rehearse","试锁一行，比较同样少改的方案，并解释连带改行")
    c.add_argument("row",type=int)
    c.add_argument("id")
    c.add_argument("--pick",type=int,default=1,help="选用的同成本方案号，默认 1")
    c.add_argument("--edition",type=Path,help="另存选定的修订稿、对读版和证明至新目录")
    c.add_argument("--text-only",action="store_true")
    c=command("export","将当前可行稿导出到新的目录")
    c.add_argument("destination",type=Path)
    c.add_argument("--text-only",action="store_true",help="只导出纯文本、创作文件和校样 JSON")
    return p


def run(args):
    path=args.draft
    act=args.action
    with lock_directory(path.parent):
        if act=="new":
            require(not path.exists(),"该文件已存在，请指定新的创作文件名")
            if args.example=="blank":
                require(args.head is not None and args.tail is not None,"空白信笺需同时提供 --head 和 --tail")
                initial=dict(format="shuang-an/1",title="无题",address="",signature="",head=args.head,tail=args.tail,
                             budgets={},locks={},chosen=[None]*len(args.head),bank=[])
            else:
                require(args.head is None and args.tail is None,"--head 与 --tail 用于 --from blank")
                initial=read(EXAMPLES/(args.example+".json"))
            save(path,initial)
            return str(path)
        d=read(path)
        if edit(d,args):
            save(path,d)
            return "草稿已保存。使用 show 校读。"
        if act=="rehearse":
            from rehearsal import rehearse
            report,trial=rehearse(d,args.row,args.id,args.pick)
            if trial is None:
                raise Infeasible(pretty(report).rstrip())
            if args.edition is not None:
                from edition import export
                proof=check(trial,dict(enumerate(trial["chosen"])))
                export(trial,proof,args.edition,args.text_only,comparison=(d,report))
            return pretty(report).rstrip()
        if act=="options":
            out=[]
            for line in domains(d)[args.row-1]:
                trial=deepcopy(d)
                trial["locks"][str(args.row)]=line["id"]
                result=compose(trial)
                if result is None:
                    detail={"conflict":witness(trial)}
                else:
                    detail={"changes":[{"row":i+1,"was":d["chosen"][i],"now":rid}
                                       for i,rid in sorted(result.items()) if rid!=d["chosen"][i]]}
                out.append(dict(id=line["id"],text=line["text"],viable=result is not None,**detail))
            return pretty({"row":args.row,"locked":d["locks"].get(str(args.row)),"options":out}).rstrip()
        old_locks=d["locks"].copy()
        if act in ("choose","pin"):
            pos=str(args.row)
            require(pos not in old_locks or old_locks[pos]==args.id,"此行已锁，请先 unpin")
            d["locks"][pos]=args.id
        proof=arrange(d)
        if act=="show":
            return show(d,proof)
        if act=="export":
            from edition import export
            export(d,proof,args.destination,args.text_only)
            return str(args.destination)
        if act=="choose":
            d["locks"]=old_locks
        d["chosen"]=[r["id"] for r in proof["lines"]]
        save(path,d)
        return show(d,proof)


def main():
    args=parser().parse_args()
    try:
        print(run(args))
    except Infeasible as e:
        print(e,file=sys.stderr)
        return 3
    except (DraftError,OSError,ValueError,ImportError) as e:
        print(f"无法完成：{e}",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    sys.exit(main())
