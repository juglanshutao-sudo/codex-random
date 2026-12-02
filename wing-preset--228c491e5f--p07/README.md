# 侧台道具预置簿 · Wing Preset

道具组长把一次联排的计划保存成 JSON，即可为左台、右台、具名保管人和每件实物打印执行单。纸单按演前、逐 cue、幕落后的顺序列出谁负责做什么，可手写场次与签名。同叫“黄铜钥匙”的两把道具在演出中始终以 K1 与 K2 分别追踪。项目 P07 由 Wing Preset 项目负责人维护，本目录自包含。

## 从第一次联排到幕落

需要 Python 3.10+ 与能打印 HTML 的浏览器，全部处理在本地。进入本目录运行命令。三个案例为虚构的《The Glass Cottage》联排版本。

```sh
python3 wing_preset.py audit examples/dress-1.json
python3 wing_preset.py packet examples/dress-1.json --sheet wing/left --sheet wing/right -o wings.html
python3 wing_preset.py audit examples/dress-2.json
python3 wing_preset.py diff examples/dress-1.json examples/dress-2.json -o changes.html
python3 wing_preset.py diff examples/dress-2.json examples/dress-3.json -o repair.html
python3 wing_preset.py packet examples/dress-3.json --sheet reset -o curtain.html
python3 -m unittest discover -s tests -v
```

第二版把 Q2 的 K1 改放左台。Q3 的 K2 照常交给 Bo。Q4 的 K1 接物计划仍写右台，审计会给出左台和上次有效交接 drop-1，并返回状态码 2。第三版让 Kit 在 Q3a 把 K1 搬到右台，此后 Q4 接物有效。将 HTML 在浏览器打开后打印，同一版纸单可供多场演出重复签领。这里是已经生成的[两侧执行单](examples/wings.html)、[修订通知](examples/change-call.html)和[修正后的复位单](examples/curtain.html)。

`audit` 返回 0 表示模拟交接全部成立，2 表示存在保管冲突。输入或写盘失败返回 1。即使有冲突，`packet` 和 `diff` 仍能生成标有 HOLD 的复核稿并返回 0。默认输出到标准输出，用 `-o` 写文件。两者都支持 `--format json`。不传 `--sheet` 生成全套，包括 `wing/left`、`wing/right`、`person/<ID>`、`copy/<ID>`、`reset`。角色单收录受让人、交出者及执行人；台侧单收录所属岗位或场所有关的动作。

## 编排一场自己的演出

复制 [dress-1.json](examples/dress-1.json)，更改标题、人物和 cue。每次修订保存为新文件，沿用同一 `production`，更换 `revision`。文本用 UTF-8。主键在同表内唯一，字段区分大小写。

| 记录 | 填写约定 |
|---|---|
| 顶层 | `production` 是跨版本剧目 ID，`title` 为标题，`revision` 为纸单版次。四个数组全部填写，空数组允许。 |
| places | `id,name,kind,wing`。种类取 person、station、stage。wing 填 left、right 或 none。左右以面向观众的演员为准。流动演员用 none，固定侧台人员可填侧别。 |
| props | `id,name,preset,home,preset_by,reset_by`。每件实物独立编号。preset 是开场前的已计划位置，home 是散场收回点，两者可不同。两名负责人字段引用 person。 |
| cues | `id,name,scene,order`。全剧共用正整数 order，必须唯一。建议留 10、20 等间隔便于插 cue。跨版本保留稳定 ID，名称和场次可改。 |
| moves | `id,cue,prop,step,from,to,operator`。稳定动作 ID 标识一次交接，step 是同 cue 内的正整数。from、to 引用不同保管位置，operator 引用具名 person。一个 cue 可包含多个步次、多个实物。 |

双写 JSON 键、拼错字段、悬空引用与重复 ID 在导入时给出错误。同件实物在同 cue 同 step 的多个动作全部报 collision，不按文件行顺序猜测。不同实物在同一拍独立移动。首次起点不符后保持原模拟位置，后续起点匹配的动作可推进推定路径，并保留 conditional 标记和上次可信动作。组长据此先定位实物再确认复位。修订并重新审计可以消除冲突。工具模拟计划，现场的交接和签领由剧组确认。

对照引擎按稳定动作 ID 对齐，两版分别重放，再列出直接增删改、连带冲突、仍有效和恢复有效的动作。按每页实物和动作比较旧指令与新指令，执行人换岗、预置更改、终点变化和清单顺序改变都会出现在受影响的页。移动重命名时保留 ID。删除再新增 ID 在对照中作为两个动作。

## 依据与边界

Simpson College 的岗位手册要求道具组制作预置清单、道具追踪表和演前/演中/演后分工。UTA 舞监手册要求技术合成前列出演员和工作人员的道具移动。这两份公开材料支撑输出清单的选择。两版纸单之间逐件追溯的实际采用率及现场低照度下的可读性仍需剧组试演。[Simpson College](https://simpson.edu/app/uploads/2024/11/Backstage-Crew-Positions-Master-List-1.pdf) · [UTA](https://cdn.prod.web.uta.edu/-/media/project/website/cola/theatre/students/reference/sm-handbook-v0124.pdf)

| 产品参照 | 公开功能与本项目的取舍 |
|---|---|
| [Scenvori](https://nodvera.io/en/scenvori/) | 其介绍涵盖离线道具连续性核查、分台侧纸单和散场清单。这里以两份可归档的 JSON、稳定实物号和逐条修订纸单作为交付重点。 |
| [Stage Write](https://www.stagewritesoftware.com/mti) | 走位图组织演员、道具与布景位置。本文将位置表示为舞台点位、道具桌或人员，便于核对交接起点。 |
| [BackstageOS](https://backstageos.com/resources/guides/how-to-track-props-for-a-play/) | 道具追踪实例说明道具从另一侧退场后需要专人移回。样例把这趟搬运写成具名 runner 动作，所有相关岗位都收到纸单。 |

范围为可重复使用实物的预置及计划排练，不涉及消耗品库存、演员行动时间预算或灯控执行。可信度最难处理的是同拍交接歧义和一处改动引起的跨 cue 连锁失效。验收包括同型实物身份隔离、行乱序结果不变、冲突追至上次可信交接、差异单保留无影响的其他钥匙、修复后追溯至实际计划返还人。阶段证据在 [evidence](evidence)；主入口为 wing_preset.py，ledger.py 负责验证和回放，paperwork.py 负责纸单和版本比较。

### 只交给受影响的岗位

`python3 wing_preset.py diff examples/dress-1.json examples/dress-2.json --sheet wing/right -o right-change.html` 单独汇出右台受影响的指令及相关动作。可重复传入岗位名。未知或本次没有改动的岗位会得到诊断和可选岗位清单。每条旧、新指令都保留实物编号与名称；当前保管链有断点时，摘要与相关岗位页分别印出 **HOLD** 和需现场核对的实物。[右台实际通知](examples/right-change.html)

[本批来源与使用条件](../_lab/batches/20261201-228c491e5f/sources.md) · [独立审查](reviews/README.md)
