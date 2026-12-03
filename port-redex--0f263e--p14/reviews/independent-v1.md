# 独立复核 V1 · 2026-12-02 UTC

评审人 /root/p13。批次快照 c7e6cf7。运行前在项目目录执行 `sha256sum -c evidence/v1.sha256`，核心、测试和演示三个文件均为 OK。未修改产品文件。结论为**图归约核心通过所测算例，项目身份和公开回放流程需要修正**。

## 发现

1. **身份字段与登记冲突。** 本地 `project.json` 的 `project_id` 是目录名 `port-redex--0f263e--p14`，登记的 `project_id` 是 `20261202-0f263ef70aef-P14`。使用登记 ID 查询时无法用项目文件确认同一对象。复现可读取 `python -c "import json; print(json.load(open('project.json'))['project_id'])"` 并与相应 P14 登记比较。
2. **成品用户没有可调用的轨迹回放入口。** 两种策略都会产生正确的原始差分，但是拿到保存的 V1 结果后，只有测试内部的 `apply_trace()` 可重建它。将 `python3 port_redex.py demo/two-sums.json > /tmp/port-result.json` 的结果交给 `python3 port_redex.py /tmp/port-result.json`，得到输入缺少 agents、rules 的错误。从输出取 net 替换原始 net 只会继续求值。建议增加公开回放入口，能看中间步的网，在发现无效编辑时指出步号。这直接覆盖批内承诺的学习者操作，并应重新测试已保存结果及篡改记录。
3. **编码说明比实际接受范围窄。** 将正常样例转存为 UTF-16 加 BOM 后，CLI 成功退出（0），实际使用 bytes 传给自动嗅探的 json.loads。可明确支持 Python 可识别的 JSON 字节编码，或严格按 UTF-8 解码；两种行为均应有复验。复现可执行 `python -c "from pathlib import Path; Path('/tmp/port-utf16.json').write_bytes(Path('demo/two-sums.json').read_text().encode('utf-16'))"`，再运行 `python port_redex.py /tmp/port-utf16.json`。

## 独立操作与反例

`PYTHONDONTWRITEBYTECODE=1 python -B -m unittest -v`，原有 5 项均通过。另以子进程实际调用 CLI。左策略首对为 aadd/axs0，右策略首对为 badd/bxs0。独立按开放边 @a、@b 跟线，从 S 的 0 口进、1 口出，两种策略均在 5 步后到 Z，读数都为 5 和 2。

构造旋转方向的活动对，并留一根与活动对无关的外部线。从本目录执行下面的命令即可复现拓扑边界。原有 3 个线圈，第一套规则得到 4 个圈，第二套经多段拼接维持 3 个；两案均留下 @u—@v 和 @keep—@still。

```sh
python - <<'PY'
import json, pathlib, subprocess
doc = {"agents":{"A":2,"B":2},
       "rules":[{"pair":["B","A"],"nodes":{},"wires":[]}],
       "net":{"nodes":{"one":"A","two":"B"},"interface":["u","v","keep","still"],"loops":3,
              "wires":[["one:0","two:0"],["one:1","two:2"],["one:2","@u"],
                       ["two:1","@v"],["@keep","@still"]]}}
for pairs in ([["L:2","R:1"],["L:1","R:2"]],[["L:2","R:2"],["L:1","R:1"]]):
    doc["rules"][0]["wires"] = pairs
    file = pathlib.Path("/tmp/port-seam.json")
    file.write_text(json.dumps(doc))
    print(json.loads(subprocess.check_output(["python3","port_redex.py",str(file)]))["net"])
PY
```

另以两个零元 A/B 的活动对替换为四个零元 Z、两两主口相连。预算 3 得到 node-limit/0 步/2 节点；预算 4 得到 stuck/1 步/4 节点和缺规则的两对 Z。节点预算恰好等于新网大小时能完整执行，拒绝超限步骤时现场保留。
