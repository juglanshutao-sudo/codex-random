# P16 正弦规量块组 · 额外独立反例复验

评审人 `/root/audit_replication`，2026-12-02 UTC，Linux/CPython 3.12.14。最终受审提交 `18f4e9ca0673c4b6da299eedf02ff2e2d7e0217a`，V1 对照 `bf3f933e5e0c8dea0f23a386b2f6ad72e4f4e8b4`。从冻结项目目录执行，结果写入临时目录。

**正式结论：通过。** 两个 V1 反例均得到处理。额外独立笛卡尔积枚举确认目标上下侧代表、最小名义角差、最小堆高差及整盒允差的最少块数与最坏误差排序。

## 命令与主样本

```sh
python3 -B -m unittest discover -s tests -q
python3 -B sine_stack.py examples/bench.json --tolerance-arcsec 1.55 --samples 1 > /tmp/rvfin68_tb
cmp evidence/tolerance-bench.txt /tmp/rvfin68_tb
python3 -B sine_stack.py examples/workshop32.json --tolerance-arcsec 2 > /tmp/rvfin68_tw
cmp evidence/tolerance-workshop.txt /tmp/rvfin68_tw
python3 -B docs/check_workshop.py > /tmp/rvfin68_to
cmp evidence/tolerance-oracle.txt /tmp/rvfin68_to
```

16 项测试通过，三个允差产物均逐字节重建。32 件主样本查出 41,356 个几何合法堆叠，±2″ 条件下只有 G09、G13、G28、G29 的四块组合合格，最坏角差 1.78110683″。30° 工作台样本在 ±1.55″ 和显示一组时返回 D+D。

## 对照与压力边界

- 100 mm 中心距、80°、97 或 99.8 mm 各一块。V1 的列表只见 99.8 mm。最终版同时报告两边；高度最近 99.8 mm，对应角差 +6.37569251°；角度最近 97 mm，对应 −4.06986775°。
- 100 mm 中心距、30°，中心距误差界 15 nm，五块同为 50 mm、界值依次为 100,000/10,000/1,000/100/1 nm，一次只许一块，最多展示一组。V1 提供排首且最宽的 b0；最终版选界值最窄的 b4。独立角点法算得其最坏角差 0.02024480″。用 `plan(cfg,1,'0.020')` 得 unattainable，`plan(cfg,1,'0.021')` 得 met 且返回 b4。
- 在以上两例之外，以独立种子 151623 生成 70 份含重复尺寸、不同件数和不同界值的库存。共 72 份库存，穷举 1,378 个合法堆叠。在多个固定阈值和每例自身最优误差附近作共 426 次查询，132 次达到允差，294 次不可达。逐查询检查各块数中紧邻目标的上下高度或命中高度，核对 1,738 个高度代表的标识、界值和角区间。所有项目相符。
- 独立算法仅用笛卡尔积逐件计数，按整数 nm 和分数计算几何比例，比较每一可行配组的名义角差及误差盒端点。角区间比较阈值为 1e−10°，最坏误差一致性阈值为 1e−7″。这次复核覆盖给定误差盒模型，设定角与实际计量、每块真实修正量或温度效应的联系未经实物验证。

## 可执行的额外穷举

以下脚本保存为 `/tmp/final-p16-extra.py`，从项目目录执行 `python3 -B /tmp/final-p16-extra.py`。除调用待检验的 `plan` 外，库存、完整配组、分类与允差预言均由审查脚本独立生成。

```python
import json,math,random
from itertools import product
from pathlib import Path
from decimal import Decimal
from fractions import Fraction
def cases():
    def spec(arg,items,limit,cb=0,jb=0):
        return dict(center_mm="100",angle_deg=str(arg),center_bound_nm=cb,joint_bound_nm=jb,max_blocks=limit,inventory=[
            dict(id="b"+str(i),mm=f"{height/1e6:.6f}",qty=count,bound_nm=bound)
            for i,(height,count,bound) in enumerate(items)])
    yield "highangle",spec(80,[(97_000_000,1,0),(99_800_000,1,0)],1)
    yield "sameheight",spec(30,[(50_000_000,1,b) for b in (100_000,10_000,1000,100,1)],1,15)
    rng=random.Random(151623)
    for i in range(70):
        uniq=[(rng.choice(range(5,76))*1_000_000,rng.randint(1,2),rng.choice((0,1,20,1000))) for _ in range(5)]
        yield f"seeded{i:02}",spec(rng.choice((0,13,30,49,70,80,85,89,90)),uniq,rng.randint(1,4),rng.randrange(1500),rng.randrange(101))
def enumerate_rows(cfg):
    inv=cfg["inventory"]
    L=int(Decimal(cfg["center_mm"])*10**6)
    target=float(cfg["angle_deg"])
    rows=[]
    for mult in product(*(range(x["qty"]+1) for x in inv)):
        k=sum(mult)
        h=sum(int(Decimal(b["mm"])*10**6)*v for b,v in zip(inv,mult))
        if k>cfg["max_blocks"] or h>L: continue
        b=sum(x["bound_nm"]*v for x,v in zip(inv,mult))+max(0,k-1)*cfg["joint_bound_nm"]
        cb=cfg["center_bound_nm"]
        angle=lambda frac: math.degrees(math.asin(min(1,max(0,float(frac)))))
        a=angle(Fraction(h,L))
        low=angle(Fraction(h-b,L+cb))
        high=angle(Fraction(h+b,L-cb))
        ids=tuple(x["id"] for x,v in zip(inv,mult) for _ in range(v))
        rows.append(dict(count=k,height=h,ids=ids,error=abs(a-target),interval=(low,high),bound=b,
                         worst=max(abs(low-target),abs(high-target))))
    return rows
import sys
sys.path.insert(0,str(Path.cwd()))
from sine_stack import plan
totalrows=checks=met=miss=brackets=0
for label,cfg in cases():
    allrows=enumerate_rows(cfg)
    totalrows+=len(allrows)
    center=int(Decimal(cfg["center_mm"])*10**6)
    target=float(cfg["angle_deg"])
    intended=center*math.sin(math.radians(target))
    diffs=[(abs(t['height']-intended),t['count']) for t in allrows]
    exact=min((t['error'],t['count']) for t in allrows)
    def valid(t):
        return t['height']-t['bound']>=0 and t['height']+t['bound']<=center-cfg["center_bound_nm"]
    possible=[t for t in allrows if valid(t)]
    best=min(t['worst']*3600 for t in possible)
    for tol in sorted(set((0,1.55,2,10800,round(max(0,best-0.01),6),round(min(324000,best+0.01),6)))):
        sol=plan(cfg,1,str(tol))
        for row in sol['by_count']:
            heights={t['height'] for t in allrows if t['count']==row['count']}
            target_fm=round(intended*10**6)
            expected_bracket=set()
            for sign,fn in ((-1,max),(0,min),(1,min)):
                values=[h for h in heights if ((h*10**6>target_fm)-(h*10**6<target_fm))==sign]
                if values: expected_bracket.add(fn(values))
            assert expected_bracket=={v['height_nm'] for v in row['bracket']}
            for v in row['bracket']:
                k=row['count']; h=v['height_nm']; b=v['height_bound_nm']
                same=[t for t in allrows if t['count']==k and t['height']==h]
                assert b==min(t['bound'] for t in same)
                closest=[t for t in same if t['ids']==tuple(sorted(v['pieces']))]
                assert len(closest)==1
                assert max(abs(a-b) for a,b in zip(v['angle_interval_deg'],closest[0]['interval']))<1e-10
                brackets+=1
        angle=sol['angle_choice'];h=sol['height_choice']
        assert abs(abs(angle['signed_angle_error_arcsec'])/3600-exact[0])<1e-10
        assert abs(abs(h['height_nm']-intended)-min(diffs)[0])<1e-5
        expected=[t for t in possible if t['worst']*3600<=tol+1e-8]
        chosen=sol['tolerance']['stack']
        if expected:
            opt=min(expected,key=lambda t:(t['count'],t['worst'],t['error'],t['height']))
            assert chosen is not None and len(chosen['pieces'])==opt['count'],(label,tol,opt,chosen)
            assert abs(chosen['worst_angle_error_arcsec']-opt['worst']*3600)<1e-7
            met+=1
        else:
            assert chosen is None,(label,tol,chosen)
            miss+=1
        checks+=1
    if label in ('highangle','sameheight'):
        print(label,'height',sol['height_choice']['pieces'],'angle',sol['angle_choice']['pieces'],
              'tightest',sol['by_count'][1]['stacks'][0]['pieces'],'minworst',best)
print('cases',72,'legal',totalrows,'tolerances',checks,'met',met,'unattainable',miss,'brackets',brackets)
```
