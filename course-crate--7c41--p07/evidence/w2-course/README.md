# W2-COURSE · P07 r2 隔离候选

本次恢复了原工作区里的 r2 实现、测试、项目说明和作者验证记录。四个文件逐字节比对一致。源码 `course_crate.py` 的 SHA-256 为 `b119925fea3b560838fca3033ab5cdb91db2836733bc81f39b15e49501812a58`。本工单仅覆盖原批次 `20261201-7c41e938-P07` 的课程包离线检查。

父提交 `4126da5d3dcfe0dc69546ef44ed2e32eac890173` 是退回的 r1。发布候选前，本地 Git 能读取它，GitHub 按 SHA 查询返回 422。对父提交运行恢复的原探针，输出与留存的 [mixed.json](mixed.json) 逐字节相同，8 项中有 4 项通过。[原 r2 工单](https://github.com/juglanshutao-sudo/codex-random/blob/eaf99b52bde9d95cded5061a0a299820a5067827/orchestration/dot-v4-original-7c41e938/pilot-repair-r2.json)

| 检查 | 本次实测结果 |
|---|---|
| 三种 CLI 输出，8 组混合参数 | 文本、JSON、CSV 的启动地址逐项与预期相等，8/8。含空查询的本地路径保留为 `course/modules/light/%E5%85%89.html?#it`。[逐项输出](mixed-r2.json) |
| 同包 4 个活动入口 | 三种输出均得到预期地址。两个活动共享同一资源，三个本地活动保持 ready，外部活动保持 external，资源闭包与反向引用一致。 |
| 独立复验的 4 份混合 ZIP | SCORM 2004 和 1.2 各覆盖显式声明版本、缺省版本两种情况。每包含 7 项活动与 7 个资源。28 个活动在三种格式中的 84 个地址均符合预期。共享文件保留显式空查询和 5 条反向引用。独立评审者复核后，批次执行者从保留的探针再次生成了相同的逐项结果。[混合包实测](paired.json) |
| 原有 6 份课程包 | 本次将退出码、完整 JSON 输出字节与原评审留存的六份报告逐一比较，全部相同。Adapt 和完整博物馆包退出 0，缺件博物馆和三个 Moodle 对照包按预期退出 1。[样本与输出摘要](six-controls.json) |
| 原始资料 | `samples/` 中 10 个文件与原交付目录逐字节一致，Git 树为 `7ca903bf2626585ecf011f88d522ebd99bb19a9f`。 |
| 项目回归 | Python 3.12.14，26 项通过。另单独运行基址解析及版本分支两项测试，均通过。 |

SCORM 2004 按 IMS CP §4.2 将查询开头的活动参数追加到完整启动地址。当资源为 `lesson.html#red`、活动参数为 `?lang=en` 时，输出为 `lesson.html#red?lang=en`。浏览器将 `red?lang=en` 解析作片段。SCORM 1.2 仍按项目原有规则将查询置于片段之前。本次验证覆盖离线生成的地址、包内资源和报告。[IMS Content Packaging §4.2](https://www.imsglobal.org/content/packaging/cpv1p1p4/imscp_infov1p1p4.html)

## 复验命令

在项目目录下运行。混合探针会输出所有观察值，下面的断言逐项检查实际地址，并在有差异时返回失败。

```sh
out=$(mktemp -d)
python -B -m unittest -v
python -B evidence/w2-course/mixed_probe.py . "$out/mixed" > "$out/mixed.json"
python -c 'import json,sys; rows=json.load(open(sys.argv[1])); assert len(rows)==8 and all(r["matches"] and set(r["actual"].values())=={r["ims_literal"]} for r in rows); print("8/8, JSON/CSV/text")' "$out/mixed.json"
cmp "$out/mixed.json" evidence/w2-course/mixed-r2.json
python -B evidence/w2-course/fragment_probe.py . "$out/four" --expect-fixed
python -B evidence/w2-course/check_controls.py
python -B evidence/w2-course/paired_authoring.py . "$out/paired" > "$out/paired.json"
cmp "$out/paired.json" evidence/w2-course/paired.json
```

原始 [mixed_probe.py](mixed_probe.py) 的 SHA-256 为 `64193cc507a5539bd3d9d4008c4ab5a58081ddbce1fde40a52119c76148a655f`。退回版本的 [mixed.json](mixed.json) 为 `28a8a60034ba8b71354196a8ff2774ebfccf04bfbcc188d2aa523a5a7bfe4eb2`。两份原文件均按原字节保存。[恢复出的 r2 作者记录](../activity-parameters-r2.txt)
