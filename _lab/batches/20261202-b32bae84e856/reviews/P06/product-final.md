# P06 · V3 终审

**独立通过。** 旧发布件如今可以带本地交接凭据原样导入，重复主体受到约束。原提议遇到新快照时，命令能区分维持、改约和已无后续解，并精确定位令结论改变的一秒钟。

冻结提交 `d369c71cb182d9a6fbe5cf4cda8698f04cdb96c4`，项目树 `dcc3ffdacae6f29d1fa405a9e1c224df068a5823`。2026-12-03 由 V1 非作者评审者使用 `git archive <提交>:quorum-window--b32bae--p06` 导出到新临时目录，Python 3.12.14。独立运行 `python3 -B -m unittest discover -v`，16 项通过。

## 上轮移交与身份判定

此次直接取上轮从 Busy Veil 获取的 282 字节 peer.ics，`cmp` 确认与现有 examples/busy-veil.ics 逐字节相同。原件 SHA-256 为 `5ae37863bd103df551b107650fc68d28a4c4f3ff3af30e689fb79985c0147255`。以 examples/busy-veil.json 为清单，仅改 file 指向旧原件。运行 `python3 -B quorum.py plan 清单 --save 报告`，接着 `show 报告`，返回 0。两种策略均为 14:00–16:30 的 150 分钟被阻，60 分钟会议起点可取 16:30–17:00 UTC，JSON 保留原始散列与交接凭据。用 `show` 再打开初审时保存的 V1 四片段报告，与初审文本 `cmp` 也返回 0。

| 只改变的输入条件 | 实测结果 |
|---|---|
| 上轮原清单未附 binding；或 complete 改为 false；或绑定散列改为 64 个零 | 各退出 2，分别指出缺绑定、缺完整性声明、原件 SHA 不符 |
| 给副本加入 METHOD:REQUEST，连同散列更新 | 退出 2，拒绝请求 |
| 上轮同一主体的两份发布，`mailto:room@example.test` 与 `MAILTO:room@EXAMPLE.TEST` 分别分配给 A、B | 退出 2，报告主体已分配给另一代号 |
| 将上述两发布都分给 A；或把 B 的邮箱本地部分改为 `Room` | 两者分别退出 0；前者合并同主体片段，后者保留区分 |

## 前后两份报告能否改变约会决定

```sh
python3 -B quorum.py plan examples/update-before.json --save before.json
python3 -B quorum.py plan examples/update-after.json --save after.json
python3 -B quorum.py compare before.json after.json 2026-11-02T16:30:00Z
python3 -B quorum.py compare before.json after.json 2026-11-02T16:30:00Z --policy lenient
python3 -B quorum.py compare before.json after.json 2026-11-02T16:45:01Z
```

16:30 的一小时提议在旧报告可排。更新只改变 B 的来源，前 900 秒由覆盖内空闲变为暂定。严格策略改为不可排，阻挡者 B，最早替代为 16:45。宽松策略仍可排，最早起点 16:30。若提议从 16:45:01 开始，严格策略发现 1 秒硬忙，最早替代为 null。

另保留 A 的同一份原件与 B 的 15 分钟暂定，把 B 新版 ICS 的 `174500Z/PT15M` 改为 `174459Z/PT15M`，即把稍后的硬忙提早一秒；清单指向新 ICS，重新 plan、compare。对原 16:30 提议，严格策略的替代从 16:45 变为 null，因为暂定结束至硬忙开始只余 59 分 59 秒；宽松策略仍报告可约 16:30。对照单元测试另覆盖失去来源后为 unknown、重排相同片段无变更，以及前后参与人或会长不匹配的拒绝。

通过范围为秒精度 UTC、本地完整快照和相同身份映射的已保存报告。来源绑定需召集人实际确认，跨报告 A、B 代号须始终代表同一主体。此轮未实接会议服务或衡量外部用户满意度。[Busy Veil 的固定原件](https://github.com/juglanshutao-sudo/codex-random/blob/ba83e221ecc55c263254053181c03163147c4b0f/busy-veil--62de97--p07/examples/shared.ics)
