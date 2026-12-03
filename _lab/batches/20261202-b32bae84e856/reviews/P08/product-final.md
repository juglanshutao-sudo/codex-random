# P08 封底书号校样独立终审

结论为通过。共同冻结提交 `f4e3be4ed45194333d8e3f784055934c7aece41a`，项目树 `dac82cce93307596cb6c6342b9849ebe3d994a5e`。

- **新版截图。** 实际打开交接桌面与手机图。两处都在清单前显示三类计数；手机新增上一版次、下一版次和当前位置，原来的横向书脊旁已有明确入口。
- **首轮门槛。** 用自制 XML 改序号为 QA-终检，CSV 中给 COAST-HB 的封底串前后各加两个 ASCII 空格。初校 JSON 的 `editions[0].cover_isbn` 和 `raw.cover_isbn` 都逐字符保留四个空格。
- **两轮交接。** 将两个交换的扫描码换回登记值，给 FIELD-01 改书名，移除 TIDE-PB，新增 QA-NEW，倒排 CSV，并把 COAST-HB 的封底外围改成前制表符、后一个空格。在提交复校前先选缺少必需列的 CSV，页面报错，能在同一窗口重试。交接按 SKU 显示消项 2、仍待复核 2、持续相符 1、基准变更 1、未交回 1、新收 1。未交回项的本轮问题值为 null，未将其旧问题销项。
- **导出和重开。** 直接下载 JSON 后在 Python 独立比较初校 CSV、改回 CSV 及 XML 的三份 SHA-256，全部吻合。交接条目的前后原文各含预期空白。将下载 HTML 单独放到回环服务重开，七个当期版次及八条交接记录均可读。随仓额外回归运行成功，另验证了新检出与重复回稿保护。

## 复验命令

从批次 work 目录运行。上述浏览器实验用独立的 Chromium、390 px 视口和本机静态服务，另执行以下随仓交叉检查。

```sh
run_dir=$(mktemp -d)
git ls-tree f4e3be4ed45194333d8e3f784055934c7aece41a -- edition-number-proof--b32bae--p08
git archive --worktree-attributes f4e3be4ed45194333d8e3f784055934c7aece41a edition-number-proof--b32bae--p08 | tar -xC "$run_dir"
cd "$run_dir/edition-number-proof--b32bae--p08"
python tests/rounds.py v3
```
