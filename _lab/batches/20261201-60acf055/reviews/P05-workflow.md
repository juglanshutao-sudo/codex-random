# P05 测站工作流独立审查

评审任务 /root/p06，责任为使用、实现及交付。检查只读 V1-P05，树对象 `751578e0428db4755402c188c395b82f5f774e34`。在 Linux/Python 3.12.14 运行，所有新文件写入 /tmp/review-60-workflow-P05。检查 CLI、解析器、README、真实 CEDA 压缩原件、训练档和输出 CSV。未运行外部 GNSS 解算软件。

## V1 实跑

从快照根目录执行 `TMPDIR=/tmp/review-60-workflow-P05 python -B -m unittest discover -s tests -v`，11 项通过。独立探针执行命令为 `python -B /tmp/review-60-workflow-P05/probe.py /workspace/review60/V1-P05 /tmp/review-60-workflow-P05/run-V1`。核心检查可在新的输出路径复现。

```sh
python -B epoch_ribbon.py examples/CEDA00USA_R_20182100000_23H_15S_MO.rnx.gz --start 2018-07-29T00:00:00 --end 2018-07-29T23:59:45 --out /tmp/review-60-workflow-P05/ceda-new
python -B epoch_ribbon.py examples/training.rnx --start 2026-12-01T00:00:00 --end 2026-12-01T00:00:10 --tolerance 0.002 --out /tmp/review-60-workflow-P05/training-new
```

- 从 gzip 原始文本枚举标志 0/1 且有卫星的记录，以时、分、秒直接换算当日秒数。对照 `set(range(0,86400,15)) - observed` 与从 `gaps.csv` 展开的所有缺格，两个集合完全一致。4675 个不同观测时刻、1085 个缺格、815 段。最长 115 格。
- 重新打开训练档输出，缺格恰为 0、3–5、7、9–10；三次重复占格被单列。输入压缩包剔除结尾 8 字节，在创建报告前以状态 2 拒绝。向已存在的报告目录发起第二次导出也返回 2，对原报告所有文件逐个复核 SHA-256，均保持一致。

## P05-W1 · 换站后的观测被归到首站

在训练档保留初始头与第一条观测，按规范加入 flag 3、一个新 MARKER NAME，再加入下一秒的合法观测。V1 终端仍标 TRAINING 且报告 2/2；保存的 summary 只含 TRAINING，一个通用 event，notices 为空。第二条观测实际来自 SECOND-STATION。按照测站资料交接场景，该结果会把接收机在另一测站的覆盖算给首站。规范 §5.3.2 将 flag 3 明确定义为新测站占用。[RINEX 3.05](https://files.igs.org/pub/data/format/rinex305.pdf)

```sh
python - <<'PY'
from pathlib import Path
s = Path('examples/training.rnx').read_text().splitlines()
body = s[:16] + ['>                              3  1',
                 f"{'SECOND-STATION':60}MARKER NAME",
                 s[14].replace('1.0000000','2.0000000'), s[15]]
Path('/tmp/review-60-workflow-P05/two-sites.rnx').write_text('\n'.join(body)+'\n')
PY
python -B epoch_ribbon.py /tmp/review-60-workflow-P05/two-sites.rnx
```

修正责任 /root/p05。建议在遇到不同标志点时给出指明新旧站名、位置和切分方式的拒绝，或明确给出以文件为单位且含所有测站的覆盖统计，同时保存转换的行号。常规档案、逐格复算及失败保护验收通过。含测站切换时的归属需修正并独立复验。

## V3 最终独立复验 · 通过

/root/p06 在只读快照 V3-P05、树对象 `bd8570b6012a1f546d4a960a9784d384258ca47e` 复验。源码中 flag 3 / 4 的 MARKER NAME 已在读入阶段检查；不同站名退出，同名再占站留下提示。重新运行 V1 独立探针，原两站文件得到退出码 2，第 18 行错误包含 TRAINING、SECOND-STATION 及拆分单站文件提示，输出目录不存在。只把第二站名换回 TRAINING，返回 0、覆盖 2/2 并提示同站再占用。P05-W1 在所测边界已关闭。

```sh
cd /workspace/review60/V3-P05
TMPDIR=/tmp/review-60-workflow-P05 python -B -m unittest discover -s tests -v
python -B /tmp/review-60-workflow-P05/probe.py /workspace/review60/V3-P05 /tmp/review-60-workflow-P05/run-V3
python -B /tmp/review-60-workflow-P05/cadence.py /workspace/review60/V3-P05 /tmp/review-60-workflow-P05/run-V3
```

13 项自带测试通过。独立复算 CEDA 按全日计划分母仍是 5760，覆盖 4675，展开报告内的 815 段后与逐格枚举的 1085 个缺格完全相同。训练场景仍为 4/11；损坏的 gzip 和重复输出目录都返回 2，既有输出校验保持一致。

针对 V3 新增的正文节拍统计，直接解压 CEDA，读取非空观测行的当日秒数、去重排序，对相邻差值另建计数。4674 对包含 13 种间距，前五为 15 s × 3860、30 s × 729、45 s × 61、60 s × 10、75 s × 4。逐组按报告两个行号回读原始记录，秒差均与所列值相等。对单站 RINEX 3 OBS 的历元覆盖、缺档、输入保护、交付文件及上述异常边界接受该版本。结果限于文件内记录的存在和时间间隔，未验证定位精度或实际停机原因。
