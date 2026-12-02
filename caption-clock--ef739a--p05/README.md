# 回行 · Caption Clock

将播放器显示过的滚动字幕画面恢复为可读的逐字稿和定时字幕。上一行滑到下一帧时，只记一次；同一行里连续说出的词、下一场再次出现的台词，以及同一画面里并排出现的相同台词均可保留。每条恢复记录附输入文件行号，供编辑回看判断。

## 运行

需要 Python 3.9+ 标准库。进入本目录后运行

```sh
python3 rollup.py examples/harbor.vtt
python3 rollup.py examples/harbor.vtt -f bundle -o harbor-review.zip
python3 -m zipfile -e harbor-review.zip harbor-review
python3 -B -m unittest -v
```

ZIP 包含 `transcript.txt`、`captions.srt`、`audit.json`。可用 `-f text`、`-f srt` 或 `-f audit` 单独导出到标准输出或 `-o` 指定的新文件。诊断写入标准错误。输出路径已存在时命令会报错，重新运行时请指定一个新文件名。相同输入与参数产生可逐字节复核的导出包。

示例之中，*Ready now.* 在第三幅画面出现，第四幅画面两行都是这句话，此时新增一次发言。第六幅画面前有停顿，故再新增一次。预期逐字稿与字幕分别见 [harbor.txt](examples/harbor.txt) 与 [harbor.srt](examples/harbor.srt)。

## 输入与判断

输入为 UTF-8 的 SRT 或 WebVTT 单路顺序画面快照。每帧须有正时长、独立时间行，帧间允许空隙。播放器按 region 指令逐条添加发言的原生 VTT 与已经展开为文字画面的字幕具有不同语义，程序对 region 声明报错。交叠的多路字幕需先按频道拆成顺序快照。

1. 将逐字时间标签和常见样式标记移除，解码字符实体，保留说话人名称。比较以清理后的整行为单位；标点、大小写、实际用词都参与匹配。
2. 比对上一幅画面的末几行和当前画面的头几行，取最长完全相等段。携带的行继续使用之前的发言编号，其余行获得新编号。
3. 相邻画面完全相同时，现画面不超过 `--bridge-ms`（默认 50 毫秒）时按短暂重绘处理；较长时两次都保留。两种情况都标记供复核。可将阈值设为 0 保留每个完全相同的画面。时间有间隙或定位参数变化时重开判断。若来源有量化造成的短缝，可设置 `--gap-ms 20`。
4. 新行同步出现时作为一个 SRT 块，开始时间为首次出现时间。仅重绘的后续画面可延长该块的结束时间。时标对应屏幕出现时间；编辑可对照原声核对说话起点。

`audit.json` 记录输入 SHA-256、参数、每幅画面中的发言编号、承接行数、每行原文件行号及出现时间、各输出块引用的发言编号。同文的相邻长画面可能是重说或重绘。仅凭文字无法确定原声，复核记录明确标出程序所选解释。屏幕改写、错字更正、换行重排会产生新行，适合编辑逐项复查。

## 作出编辑裁决

相邻画面完全一样时，可在播放器中回听，再把裁决保存为与原始文件 SHA-256、间隙和过渡时长参数绑定的 JSON。先导出待核工作表

```sh
python3 rollup.py examples/radio.vtt -f review -o worksheet.json
```

每条记录提供时间、发言、窗口编号以及时长规则的建议。将对应的 `decision` 从 `null` 改为 `hold` 表示同一次发言在屏幕停留，或 `repeat` 表示同一台词又说了一次。选择和建议相同的值即确认建议。保留 `null` 时常规导出沿用建议，`--require-reviewed` 则会列出未裁决窗口并停止导出。审核表只作用于相邻画面完全匹配的情况。

```sh
python3 rollup.py examples/radio.vtt --decisions worksheet.json --require-reviewed -f bundle -o approved.zip
python3 rollup.py examples/radio.vtt --decisions examples/radio-decisions.json --require-reviewed -f audit
```

第二条命令直接复现随附的示范裁决。窗口 2 是持续停留，窗口 5 虽短却是又一次发言。示例导出 ZIP 中的一句 *Stand by.* 与两句 *Copy.* 各有对应的来源和开始时间。工作表用错源文件、重复填写窗口、填入无效裁决都会以退出码 2 报错，输出路径保持可重试。所有演示内容为作者构造，真实现场样本另见下节。[裁决与导出的实际结果](evidence/editor-run.json)

### 多个裁决互相影响时

工作表中的 `generated_with` 记录生成它时已应用的裁决，编辑时只改各行的 `decision`。例如连续三帧都显示 *Go*，首帧标 Aya、第二帧未标人、第三帧标 Bo。若把第二帧判为停留，它就继承 Aya 的身份；此时第三帧已可确认为新发言。之前给第三帧填的 `repeat` 仍然有效，留空也可按不同说话人自动处理。若先前填了 `hold`，程序会指出帧号，应听辨后改为 `repeat` 或 `null`，或修改上游裁决。

另一种情况是前一项裁决产生了新的待核窗口。严格导出会报告其帧号。用当前工作表刷新一份新表，填写新增记录，再严格导出。原稿和已有决定可以继续核对。

```sh
python3 rollup.py examples/radio.vtt --decisions worksheet.json -f review -o worksheet-next.json
python3 rollup.py examples/radio.vtt --decisions worksheet-next.json --require-reviewed -f bundle -o final.zip
```

两种情况的三帧实测与退出码见[相依裁决记录](evidence/dependent-decisions.json)。

WebVTT 的说话人作用域可覆盖同一个 cue 的多行。在下一帧重新出现的旧行未标说话人时，合并已有归属；同词却明确标了不同说话人的行各自保留。SRT 输出转义文本中的尖括号和字符实体，重新打开后可得到原文字面内容。

## 依据与验证

[立项与参照](EVIDENCE.md) · [独立评审与复验](../_lab/batches/20261202-ef739a/reviews/P05/) · [V0 可执行试探](evidence/probe.py) · [真实滚动字幕片段验证](evidence/field-sample.json) · [迭代记录](ITERATIONS.md)。实际样本来自 yt-dlp 维护者展示的三幅画面，含逐字标签与 10 毫秒过渡帧，测试所得 2 条输出对应 2 次新增发言。样本的原文、时间与来源可在讨论中核查，仓库记录指纹和行号。[原始片段](https://github.com/yt-dlp/yt-dlp/issues/1734#issuecomment-2942559270)

示例 harbor 的文本和时标、程序与测试均为本项目原创。第三方资料用于考察和验证，权利归各自作者，仓库不含影片和网络讨论原稿。只使用 Python 标准库、shell、公开文档和实际 CLI 调用。本批次保留目录名 caption-clock；交付能力是滚动字幕复原。
