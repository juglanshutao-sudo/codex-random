# 发布回执

独立复核人于 2026 年 12 月 3 日 22:53（日本时间）从 GitHub 做了全新 HTTPS 浅克隆。16 个项目与批次材料共 641 个文件、8,390,896 字节，与研发分支逐字节一致。另核对了两份公共索引。审查、实际运行和发布分别有以下依据。

| 事项 | 版本与证据 |
|---|---|
| 研究与开发源码 | [独立研发分支最终源码 e3928ff7](https://github.com/juglanshutao-sudo/codex-random/commit/e3928ff709cc58a566e8094fec3d07183c648ae8) |
| 每项独立复验 | [各自受审提交](../review-bindings.json)与[24 份初审和 24 份终验](../reviews/) |
| 集成 | [保留两个父提交的主干合并 62bcfb96](https://github.com/juglanshutao-sudo/codex-random/commit/62bcfb9693024a37c78e3bce96fc17a94a45d023) |
| 公共展示 | [主干 084505d4](https://github.com/juglanshutao-sudo/codex-random/commit/084505d49bd6f0ed30ef3f7667264fb9d9f12a67) 重建索引。从 1,727 项增至 1,743 项，原有 1,727 条项目记录内容保持一致 |
| 共同登记 | [完成登记 09189883](https://github.com/juglanshutao-sudo/codex-random/tree/091898832adfbb4297dd02e853f9b409486a2c69/registry/20261202-f3af00c7)，本批 16 项均指向上述主干交付提交 |
| 逐项回读 | [全新克隆与文件摘要](fresh-clone.json)；[全索引、登记、受审版本与路径核对](catalog-and-registry.json) |
| 实际运行 | [16 项入口、演示及 422 个相对链接](launches-and-links.json)。所有运行入口成功，断链和过时阶段描述均为零 |

以上结果对应表内快照。每项 REVIEW.md 链接到独立评审的运行条件、反例及限制。

## 只取得本批项目

在有 Git 的终端运行以下命令，然后按项目 README 启动。四个网页项目都提供本地可操作入口，实验、资料工具和终端游戏可以离线使用已附示例。

```sh
git clone --depth 1 --filter=blob:none --no-checkout --single-branch --branch lab/20261202-f3af00c7 https://github.com/juglanshutao-sudo/codex-random.git lab-f3af00c7
cd lab-f3af00c7
git sparse-checkout set --no-cone '/*--f3af00c7--p*/' '/_lab/batches/20261202-f3af00c7/'
git checkout --detach e3928ff709cc58a566e8094fec3d07183c648ae8
```

例如在 `switchback-post--f3af00c7--p09` 目录执行 `python3 -m http.server 43109 --bind 127.0.0.1`，浏览器打开 `http://127.0.0.1:43109/` 即可开始盐湾短线。
