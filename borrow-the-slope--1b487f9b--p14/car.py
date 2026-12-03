"""Command line laboratory. Python 3.10+, standard library."""
import argparse
import json
import sys
from pathlib import Path
from slope import ACTIONS, CONDITIONS, LIMIT, STARTS, Learner, goal, move, rollout, summary, write_csv

def line(row):
    return f'{row["step"]:3d}  {row["x"]:+.5f} {row["v"]:+.5f}  {ACTIONS[row["action"]]} → {row["next_x"]:+.5f} {row["next_v"]:+.5f}  {row["stop"]}'

def main():
    p=argparse.ArgumentParser(description="借坡学车 | 训练、续训、同起点回放和人工驾驶")
    cmd=p.add_subparsers(dest="cmd",required=True)
    tr=cmd.add_parser("train",help="训练若干新增回合，写出冻结策略")
    tr.add_argument("output")
    tr.add_argument("--resume",metavar="POLICY")
    tr.add_argument("--seed",type=int)
    tr.add_argument("--layers",type=int)
    tr.add_argument("--reward",type=int,choices=[-1,0])
    tr.add_argument("--episodes",type=int,default=240)
    for name in ["trace","eval","drive","inspect"]:
        s=cmd.add_parser(name, help={"trace":"逐步回放冻结策略与启发式","eval":"同一起点集对照","drive":"手动驾驶","inspect":"查看瓦片与三个动作值"}[name])
        if name != "drive":
            s.add_argument("policy")
        if name != "inspect":
            s.add_argument("--condition",choices=CONDITIONS,default="standard")
        if name!="eval":
            s.add_argument("--start",type=float,default=-.5)
        if name=="trace":
            s.add_argument("--csv")
            s.add_argument("--step",action="store_true",help="按回车到下一帧，q 退出")
        if name=="inspect":
            s.add_argument("--velocity",type=float,default=0)
    args=p.parse_args()
    if args.cmd=="train":
        if args.episodes<1 or (args.resume and any(v is not None for v in [args.seed,args.layers,args.reward])):
            p.error("回合须为正数，续训使用存档内的配置")
        agent=Learner.load(args.resume) if args.resume else Learner(args.seed if args.seed is not None else 11,args.layers if args.layers is not None else 8,args.reward if args.reward is not None else -1)
        agent.train(args.episodes)
        agent.save(args.output)
        print(f"已保存 {args.output}，共 {len(agent.history)} 回合、{len(agent.weights)} 个有访问记录的瓦片")
        return
    if args.cmd=="drive":
        if not -1.2<=args.start<.5:
            p.error("起点应处于 [-1.2,0.5)")
        s=(args.start,0.)
        print("每步输入 l 左推、c 滑行、r 右推，支持动作串，q 退出")
        t=0
        while t<LIMIT:
            try:
                word=input(f"{t:3d} x={s[0]:+.4f} v={s[1]:+.4f} > ").strip()
            except EOFError:
                break
            if word=="q":
                break
            if not word or any(k not in "lcr" for k in word):
                print("请输入 l、c、r 组成的动作串")
                continue
            for k in word:
                s=move(s,"lcr".index(k),args.condition)
                t+=1
                print(f"{t:3d} {ACTIONS['lcr'.index(k)]}  x={s[0]:+.5f} v={s[1]:+.5f}")
                if goal(s) or t==LIMIT:
                    print("到顶" if goal(s) else "到达 200 步上限")
                    return
        return
    agent=Learner.load(args.policy)
    if args.cmd=="inspect":
        if not -1.2<=args.start<=.6 or not -.07<=args.velocity<=.07:
            p.error("位置范围 [-1.2,0.6]，速度范围 [-0.07,0.07]")
        ids=agent.tiles((args.start,args.velocity))
        info=agent.explain((args.start,args.velocity))
        reasons={"zero":"三个动作值全零，按并列顺序选择", "tie":"最高动作值并列，按滑、左、右顺序选择"}
        print("瓦片",*ids,"\n左、滑、右的动作值",*info["values"])
        print(f"已在训练档记录的活动瓦片 {info['recorded']}/{info['active']}。"
              f"{reasons.get(info['kind'],'最高动作值唯一')}。选择{ACTIONS[info['action']]}。")
    elif args.cmd=="eval":
        for name in ["learned","momentum"]:
            traces=[rollout(agent,s,args.condition,name) for s in STARTS]
            print(name,json.dumps(summary([dict(steps=len(r),goal=r[-1]["stop"]=="goal") for r in traces])))
    else:
        left=rollout(agent,args.start,args.condition)
        right=rollout(agent,args.start,args.condition,"momentum")
        if args.csv:
            write_csv(args.csv,left)
        print("冻结策略：步  原位置   原速度  动作 → 新位置 新速度     | 同起点顺速度策略")
        for i in range(max(len(left),len(right))):
            print((line(left[i]) if i<len(left) else "已完成").ljust(53)+" | "+(line(right[i]) if i<len(right) else "已完成"))
            if args.step:
                try:
                    if input("回车继续；q 退出 > ").lower()=="q":
                        break
                except EOFError:
                    break

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError) as e:
        sys.exit("无法运行："+str(e))
