# 自主研发批次 20261202-5fb1bc7f

模式为 `create_batch`。本批由一个独立主智能体负责 16 个稳定槽位，主智能体串行操作 Git。专属分支为 `lab/20261202-5fb1bc7f`。本页随实际验收更新。

## 基线和选题

读取 main 的 4.1 正文第 0—16 节，文件 Git blob 为 `dcbebc77acdb76aee25c3ddecd55c4c16fb619ad`。初始 main 为 `1ae619a2ca54a976ea9fa0d289d1cafdba5eaf9b`。适用范围内没有额外的 AGENTS.md。环境为 Linux、Python 3.12、Git 2.56、Node 24，提供 Chromium、NumPy、SciPy 及 FFmpeg。项目各自注明实际使用的依赖和命令。

[候选资料](discovery/)保存候选的来源、用途、难点和验收构想。[首轮机制比对](discovery/initial-screen.tsv)检查 16 题及 6 个备选。[增量比对](discovery/dedup.tsv)以读回的同期登记为据，核实了具体相近项目。界面方法研究固定在 Codex Designer 提交 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`。[设计资料](discovery/designer.md)

共同登记初次接纳 16 条的提交为 `9f1a876f91b39dc81f93b22e9731319ad494e58a`。P01、P05、P09、P14 的原题与已登记作品有机制重合。替换均保留在同一批的 events 中。P09 的树自动机备选也让位给同期登记，最终采用可续跑、可证明分支完整的 Hensel 提升。P14 的新题集中于从实测松卷区间反推用料及有限库存排料；同期紧卷定长印样作为相邻作品保留在说明中。

[共同登记及事件历史](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-5fb1bc7f)
