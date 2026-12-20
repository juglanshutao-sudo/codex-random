# P13 浏览器案卷持久化复核

旧页只切卷、交错编辑其他卷、从旧页重办，都曾抹去别卷记录。第一次修订保住数据，但旧页重办后会暂时少报一卷。最终修订在原页立即保留正确的计数和勾号。

2026-12-04 UTC，桌面 Chromium 156.0.8078.79，无头模式，1280 × 900。每版每项从独立浏览器上下文开始，测试中的多个标签使用同一个 HTTP 源和 Chromium 自带的 localStorage。静态资源由 Playwright 从本机文件提供。除故障注入外，所有状态均由玩家控件生成。技术复验者已读源码。三份快照的入口 HTML、JS 和 CSS 分别与相应提交逐字节核对。

| 版本 | 提交 | 独立比较 |
| --- | --- | --- |
| 基线 | `2cb25abb990d5c673b575d37a2c48078cc350a00` | 34 项中 14 项失败 |
| 第一修订 | `76d108302e1b66827f65bfb9fe8eb9807a040827` | 36 项中 2 项失败 |
| 最终修订 | `af937a5038cc91417ccb7ff6c3ab4f8982102698` | 36 项全部通过 |

修订版多两项关于旧整包和单卷新键的格式检查。各行断言包含页面、存储与重开等相关观察。同一次故障可造成多条断言失败。

| 独立操作 | 基线 | 第一修订 | 最终修订 |
| --- | --- | --- | --- |
| 两个标签先打开 A。第一页装订 A，旧页只切到 B，第三页回 A 查两张证据的回执 | 仅浏览就将 A 写回空白，归档勾与回执消失 | 原始存储和回执都保留 | 同第一修订 |
| 第一页给 A 填 `first`。第二页办 B、拆两证并填 `weft`。第一页再填 `second`，第二页再到 C 勾条件，然后刷新核对 | B 的输入清掉 A，A 的后续输入又清掉 B，切 C 后 A 再次为空 | A 留 `second`、B 留 `weft` 和两份补证，C 留勾选 | 同第一修订 |
| A 已归档时开旧页留在 A。另一页办结 C，然后旧页重办 A。在当前页、独立新页、原页切 C 后分别检查 | A 清空时 C 也被清掉 | C 的回执完整；当前 A 页显示 0/3 且 C 无勾，切 C 或从新页看才显示 1/3 | 重办后当前 A 页即显示 1/3，仅 C 有勾。C 的整条记录与重办前相等 |
| B 存下 `ink` 并刷新。只让当前页写操作抛 `QuotaExceededError`，保持可读。改填 `reed`，切 C 勾条件再回 B。恢复写入后编辑为 `reedx` 并刷新 | 同页往返保住内存中的 `reed` 与 C 勾选，磁盘仍为 `ink`。恢复写入后刷新读回 `reedx` | 同基线 | 同基线 |
| 从真实基线操作生成旧整包，包含 A 已归档、C 正勾一张证、B 已拆两证并有预测草稿。用目标版打开、编辑 B、刷新再查其他卷 | 作为同版重开对照，三个状态均可读 | 新 B 优先于旧整包，未动的 A、C 及旧整包均保留 | 同第一修订 |

**两轮截图**

1. 第一轮操作是装订 A、用旧页切 B、再从新页回 A。基线回到“芦汊何时变读？”。第一修订可见“失物归还凭据”和两张最小证据。[基线丢失回执](images/01-before-stale-browse.png) · [第一修订保住回执](images/02-after-stale-browse.png)
2. 第二轮操作是让另一页办结 C，然后在旧 A 页按“重办本卷”。两张图都截自点击之后尚未切卷的 A 页。第一修订页脚显示 0/3，顶部 C 无勾。最终修订页脚显示 1/3，C 有勾。两版的 C 数据均完整，原页后续切 C 的对照也有记录。[第一修订少报一卷](images/03-before-reset-indicators.png) · [最终修订即时显示](images/04-after-reset-indicators.png)

本次所测的异卷隔离、写失败期间的页内草稿、旧档读取和重办后的归档显示均已通过。同卷两页同时改写时的合并行为未测。

## 复跑

需要 Python Playwright、可启动的 Chromium 和含上述三个提交的 Git 仓库。下列命令从本证据包所在目录执行。在仓库的任一子目录或已集成的证据目录中均可用；若将证据包单独复制出去，先设置 `repo` 为仓库绝对路径。浏览器可执行文件不在 PATH 时，给 Python 命令传入 `--chromium /path/to/chromium`。

```sh
repo=${repo:-$(git rev-parse --show-toplevel)}
work=$(mktemp -d)
p13=dialect-locker--05fda3--p13
base=2cb25abb990d5c673b575d37a2c48078cc350a00
first=76d108302e1b66827f65bfb9fe8eb9807a040827
final=af937a5038cc91417ccb7ff6c3ab4f8982102698
for rev in "$base" "$first" "$final"
do
  mkdir "$work/$rev"
  git -C "$repo" archive "$rev" "$p13" | tar -x -C "$work/$rev"
done
python3 replay.py "$work/$base/$p13" "$work/$first/$p13" --revision-commit "$first" --output "$work/first-results"
python3 replay.py "$work/$base/$p13" "$work/$final/$p13" --revision-commit "$final" --output "$work/final-results"
```

比较第一修订时，命令因两条显示断言失败预期退出 1。最终修订预期退出 0。加 `--only-reset` 可单跑归档显示与重办的八条断言。

原始 JSONL 日志按执行顺序逐条记录点击、输入、页面状态、完整存储快照、每条断言的期望值与实测值。两份日志都包含各自运行中的基线对照和目标版，使用相同脚本。[基线对第一修订](raw/baseline-and-first.jsonl) · [基线对最终修订](raw/baseline-and-final.jsonl) · [回放脚本](replay.py)
