# P11 独立评审 · 先修课排程册

评审人 /root/p12，未参与 P11 开发或修正。V1 docket.py SHA-256 为 c8068775ff7ae7fe8118def0774121d1624960bb4afe0fe0a3bd2ce3d12376a4。最终复验针对主智能体提供的提交 53e1e24、现场 docket.py SHA-256 9345af27ab734988f06e1af76c1ebbc3616c8872b186713e32be9aea1eef1964 以及 evidence/v3.sha256 中全部 8 项。使用 Python 3，日期 2026-12-02。

## 独立发现及复验

- **位置与证据。** V1 给只有零学分容量的 F 学期安排一门占 1 学分的 X 课，得到 no_fitting_offering 证据。我把原因中的 credits 改成 JSON 的 true、学期容量改成 false，然后调用 verify，得到 verified。比较嵌套 Python 结构时，布尔值与整数发生相等比较，篡改的字段可以通过复核。
- **修正与复验。** 已将复现及检查 JSON 类型的建议送交负责人 /root/p11。负责人在 V2 改为按 JSON 类型比较，增加回归测试。对最终 V3 从 CLI 分别篡改课程学分为 true、1.0，及嵌套容量为 false。三份均报证据不匹配并退出 2。
- **新功能。** 实跑 solve --alternatives，保存、重开、verify。另写后推枚举器，不导入项目模块，按学期从后向前选择可放置的课程组，只有其所有后继已安排在未来时才允许排入。对课程目录例题，7 学期完整赋值数为 0，8 学期得 580 份，12 门课程的所有可修期集合均吻合。把计数改为 579 后复核报错并退出 2。预算 1 返回 limit/3。关闭开课与先修环两份无解证书分别保存并通过复核。
- **交付核查。** 运行 sha256sum -c evidence/v3.sha256、python3 -B test_docket.py、python3 -B evidence/catalog_oracle.py。校验 8/8 文件、5/5 测试通过，作者的逐课赋值程序也报告 7 期 0、8 期 580。README 包含所用公开目录、具体取样规则与学员假定、输入约束以及工作流；无课程许可、余位或机构排期承诺。

**结论。** 对声明的周期性完整先修和整数容量模型，未发现仍阻碍该交付范围的缺陷。该结论有独立的目录算例和证书反例复验证据。没有检验任意大学注册系统、实时开课数据或更大课程规模的交互性能。

## 独立程序与复现

进入 P11 项目目录，将以下区块存为临时 Python 文件并执行 python3 -B。程序只在系统临时目录写入输入与证书。

```python
"""Independent reverse calendar enumeration, invoked inside P11."""
from itertools import combinations
from pathlib import Path
import json, subprocess, sys, tempfile

def command(*args, expected=0):
    r = subprocess.run([sys.executable,"-B","docket.py",*args],capture_output=True,text=True)
    assert r.returncode == expected, (args,r.returncode,r.stdout,r.stderr)
    return json.loads(r.stdout) if r.stdout else r.stderr.strip()

def reverse(catalog, horizon):
    rows = {r["id"]:r for r in catalog["courses"] if r["id"] not in catalog["completed"]}
    cal = catalog["calendar"]
    possible = {c:set() for c in rows}
    count = 0
    def visit(t, pending, placements):
        nonlocal count
        if t == 0:
            if not pending:
                count += 1
                for c,n in placements:
                    possible[c].add(n)
            return
        phase = cal[(t-1) % len(cal)]
        eligible = [c for c in pending if phase["name"] in rows[c]["offered"]
                    and not any(c in rows[q]["requires"] for q in pending)]
        for size in range(min(len(eligible),phase["max_courses"])+1):
            for group in combinations(eligible,size):
                if sum(rows[c]["credits"] for c in group) <= phase["credits"]:
                    visit(t-1,pending.difference(group),placements+[(c,t) for c in group])
    visit(horizon,set(rows),[])
    return count,{c:sorted(s) for c,s in possible.items()}

with tempfile.TemporaryDirectory() as d:
    tmp=Path(d)
    source=Path("examples/meteorology.json")
    course=json.loads(source.read_text())
    out=tmp/"plan.json"
    command("solve",source,"--alternatives","-o",out)
    result=json.loads(out.read_text())
    checked=command("verify",source,out)
    assert checked["semesters"]==result["semesters"]==8
    for horizon in (7,8):
        count,choices=reverse(course,horizon)
        print("reverse horizon",horizon,"count",count)
        if horizon==7:
            assert count == 0
        else:
            assert str(count)==result["alternatives"]["schedule_count"]=="580"
            assert choices==result["alternatives"]["possible_semesters"]
            print("all possible semesters matched",len(choices),"courses")
    result["alternatives"]["schedule_count"]="579"
    out.write_text(json.dumps(result))
    print("forged choices:",command("verify",source,out,expected=2))
    puzzle=tmp/"type.json"
    puzzle.write_text(json.dumps({"calendar":[{"name":"F","credits":0}],
                                 "courses":[{"id":"X","credits":1,"offered":["F"]}]}))
    blocked=command("solve",puzzle,expected=1)
    for key,value in (("credits",True),("credits",1.0),("offering_limits",None)):
        copy=json.loads(json.dumps(blocked))
        row=copy["reasons"][0]
        if key=="offering_limits":
            row[key][0]["credits"]=False
        else:
            row[key]=value
        out.write_text(json.dumps(copy))
        print("forged reason",key,repr(value),command("verify",puzzle,out,expected=2))
    print("one-bundle budget",command("solve",source,"--budget","1",expected=3)["status"])
    for fixture in ("closed","cycle"):
        source=Path(f"examples/{fixture}.json")
        result=command("solve",source,expected=1)
        out.write_text(json.dumps(result))
        print(fixture,command("verify",source,out)["claim"])
```

实跑输出如下。

```text
reverse horizon 7 count 0
reverse horizon 8 count 580
all possible semesters matched 12 courses
forged choices: docket: alternative semester choices or optimal schedule count disagree
forged reason credits True docket: infeasibility evidence does not match catalog
forged reason credits 1.0 docket: infeasibility evidence does not match catalog
forged reason offering_limits None docket: infeasibility evidence does not match catalog
one-bundle budget limit
closed infeasible
cycle infeasible
```
