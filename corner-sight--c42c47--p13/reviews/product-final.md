# P13 墙角那一格 · 产品终验

独立评审 /root/systems_review。冻结提交 `1faa0bdfa05c0ae3716a6c4d58d0a1feda1686da`，Linux x86_64、CPython 3.12.14。按照该提交的路径、树与 blob 哈希复制到全新临时目录，所有复现均在该副本的项目目录执行。评审未修改实现、演示和测试。

## 初审复验

将 examples/gallery.json 的 grid[4] 改为 `....#...`，分别把 window 的两策略预期设为 true 和 false。对两份输入执行下列命令，其中 recheck.json 和 e.svg 每次均取新路径：

```sh
python -B sight.py run edit.json --report recheck.json
python -B sight.py replay recheck.json --query window --policy open --step 0 --svg e.svg
```

预期可见的 run 退出 1，显示 12 条断言有 2 条失败；预期受阻的 run 退出 0，12 条均符合。两个独立回放都明确当前没有挡墙、全段首挡 t=1/2 (4,4)，并在 SVG 图面、desc 和 stdout 分别给出“目标受阻 / 设计预期 可见 / 断言失败”及“目标受阻 / 设计预期 受阻 / 断言通过”。初审中的两张图曾逐字节相同，现在可从单份导出图诊断是哪种情形。亲自打开新版 twin-closed.png 和 corner-difference.png，确认“目标受阻”、双墙斜纹、差异图编号、坐标及图例可读。

## V3 实测与对照

- `python -B verify.py`、`python -B check_cli.py` 返回 0，输出与 evidence/v0-exhaustive.json、evidence/v2-cli.json 分别逐字节一致。
- `python -B check_scale.py` 返回 0。512 种 3×3 地形、2,304 个观察点、46,080 项双向/策略检查均通过。关卡图有 42 个地板，9 格两策略均可见、27 格均受阻、6 格变化；libtcod 场景有 5 格变化；封边空房间 0 格变化。128×96 四柱场景有 12,284 个目标，95 个变化，49,136 项方向与策略对照，0 分歧。本次构图 98.57 ms、V1 两次逐目标遍历 1621.48 ms、独立裁剪审核 321.79 ms。计时随机器和输入分布变化。
- 另用种子 2051 生成 10 张 13×8、墙概率 0.30 的地图，逐张随机选一个地板观察点；经 `sight.py compare map.json --from X Y --json field.json` 新建输出，独立进程以 `check_field.py field.json` 复开，得到 2,904 项双向/策略检查，全部成功。

Patel 的格边穿越、Milazzo 的柱后与转角、Ford 用于地板可见性的对称性均有对应实验。方形墙、格心到格心，算法没有承诺与菱形墙 shadowcasting 等价。SVG 旁栏只列前六项，JSON 提供全部。本次产品终验通过，初审问题关闭。
