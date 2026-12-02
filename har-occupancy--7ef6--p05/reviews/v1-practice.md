# P05 独立评审 · 请求占时对照

评审任务 `/root/practice_review`，项目 `20261201-7ef6eccb27-P05`，未参与实现。评审 V1 源码快照 `974b65ccf6c8fa0cb21f66c2400716c6a72a5076`，立项验收来自批次 discovery 的 P05 项。环境为 Linux x86_64、CPython 3.12.14，核对时间 2026-12-02 UTC。

**暂定判定**　普通 HAR 的对照闭环通过，精确舍入需要修正复验。保留边界缺陷和一种浏览器导出来源的实测限制，暂不签发结项。

## 验收与实测

- 从产品目录执行 `PYTHONDONTWRITEBYTECODE=1 python verify.py`，退出 0。共同时间边界、1000 个 raster oracle、时区等价、损坏输入、只报数字与覆盖率的路径通过。
- 执行 `python clockhar.py compare examples/sequential.har examples/parallel.har --strict --json >/tmp/p05-comparison.json`，用 `python -m json.tool /tmp/p05-comparison.json` 重新打开。两份 Playwright 导出均使用 4 条 Chromium 请求。基线与候选跨度分别为 362,567,000 ns 和 125,682,000 ns，峰值为 1 和 3，累计请求用时只减少 4,506,000 ns，直方图、忙闲时间及并发加权和分别守恒。冻结结果与说明一致。独立尝试 `python record_example.py /tmp/p05-new`，Chromium 在宿主 crashpad `setsockopt` 被拒后退出。冻结录制可以重放，本次没有重新录制。
- 独立自制双分组 HAR。声明组请求从 `2026-12-01T00:00:00.000000001Z` 和 `2026-11-30T19:00:00.005000001-05:00` 启动，均为 10 ms。第三条零时长在 UTC 第 20 ms + 1 ns。再放一条无 `pageref`、URL 含私密替代标识的记录。`pages` 给出 3 条/1 条两组，省略选择以 2 退出。分别选择 1、2 组后将 JSON 重读，基线直方图为 `0:5000000,1:10000000,2:5000000` ns，SSL 2 ms 单列，输出未出现私密替代标识。保留了合法同刻事件与零长锚点的语义。

## 待修问题与深化

**P05-01，中等，`clockhar.py:nanos`。** Decimal 乘法受默认 28 位有效数字的上下文影响，发生两次舍入。下方请求的实值严格大于 0.5 ns，精确半偶应为 1 ns，当前在 strict 模式成功输出，跨度和 wait 均为 0，记录还是零长请求。一般出口毫秒精度远低于这个阈值，常见运行不会触发。负责人 `/root/p05`，修正提交和复验待补。可用 Decimal 的整数比或局部精度安全缩放。以正半点、略高、略低和有效大值同时复验区间及阶段。

```sh
f=$(mktemp)
cat > "$f" <<'JSON'
{"log":{"version":"1.2","entries":[{"startedDateTime":"2026-12-01T00:00:00Z","time":0.000000500000000000000000000000000001,"timings":{"wait":0.000000500000000000000000000000000001}}]}}
JSON
python clockhar.py compare "$f" "$f" --strict --json
python -c 'from fractions import Fraction; print(round(Fraction("0.000000500000000000000000000000000001")*10**6))'
```

Sitespeed 同时间轴瀑布能定位请求层级的变化，Chrome 提供从 Network 面板重新导入。当前项目长处是可脚本化、匿名的墙钟分解。下一步可对常见两种导出实际跑同一确定性负载，增加阶段覆盖差警示，证明连接复用和缺值不会被误读成性能变化。报告阶段原始差量可继续保留，并给出覆盖可比的子集和分母。这样能补上现有瀑布与纯聚合之间的定位差距，仍可维持默认匿名输出。 [Sitespeed Compare](https://github.com/sitespeedio/compare) · [Chrome Network reference](https://developer.chrome.com/docs/devtools/network/reference/) · [HAR 1.2](https://github.com/ahmadnassri/har-spec/blob/master/versions/1.2.md)
