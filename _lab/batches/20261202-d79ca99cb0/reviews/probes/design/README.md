# P12、P13、P14 独立复验

在本目录执行。把 REPOSITORY 替换为含三个项目子目录的仓库根目录，把 OUTPUT 替换为可写的输出目录。输入和原始输出随本目录分发。所有运行结果写入 OUTPUT 的 v1 或 v3 子目录；同阶段重复运行会更新其中的生成文件。

```sh
python replay.py --repo REPOSITORY --out OUTPUT
python replay.py --repo REPOSITORY --out OUTPUT --project p13 p14
```

默认检查 V3。若仓库检出了下表 V1 提交，可以用下列命令重现初评表现。V1 两个已知问题的预期是被实际观测到。

```sh
python replay.py --repo REPOSITORY --out OUTPUT --stage v1
```

| 项目 | 签署初评版本 | 签署终验版本 |
| --- | --- | --- |
| P12 纸上日蚀 | 3afd30d65d2230c11a528dd969a2951ac4836271 | 24cf5d3a40adf969ce6f2781db6c7f9f7c383c95 |
| P13 Fork Normal | 3afd30d65d2230c11a528dd969a2951ac4836271 | fafdfbea4fee28d3ae28b10e3b8efae6db457e13 |
| P14 区间法庭 | 3afd30d65d2230c11a528dd969a2951ac4836271 | ad50f4fa9be0f05c160c7ce85a3df3842a2419e3 |

P13、P14 仅使用 Python 标准库。P12 还需要 Python Playwright、Pillow、Node.js、Inkscape、Poppler（pdfinfo 与 pdftoppm），并需要允许子进程启动 Chromium 和使用本机回环地址。脚本优先使用 CHROMIUM 环境变量，其次通过 PATH 找 chromium 或 google-chrome，最后使用 Playwright 安装的 Chromium。复验时建议使用 Python 3.10 以上。

## 可核查的输入与结果

- P12 从空白重绘六帧 Signal blade，与 fixtures/p12/signal-blade.json 的原稿逐项对照，另查重开、旋向、印刷盘和 PDF 取样 GIF。observed/p12-v1-blank.png 与 p12-v3-blank.png 保留初评、终验的真实输出，对应空帧的 786 个与 0 个异常像素。V3 还检查套描回绕、浓度、窄屏、编辑轮廓与实际导出。observed/p12-clearance.txt 是独立终验时另行重跑项目自带 tests/clearance.py 的原始输出，该完整 6–16 帧矩阵可在 P12 项目目录单独运行。本项没有实体裁切或镜面装配结果。
- P13 的 fixtures/p13/duplicate-verdict.json 保留两处同名键，需用原文件进行验证。另存四份真正 V1 证书与其规则，以及三节点/四节点循环的原始规则和 V3 证书 observed/p13-closed-cycles.json。回放同时检查降低预算、删成员、错父边、嵌套键歧义和加入共同出口。V1 仍会接受歧义证书，V3 会拒绝。
- P14 的 fixtures/p14/negative.json 是带三个原始行 id 的初评冲突；audited-cycle.json 加入一条独立来源。observed/p14-core.json 是对应的实际压缩核及三个必要性模型。回放核验子集、证明覆盖、删行见证、预算与源哈希，并将 48 组固定种子的独立网络与端点穷举比较。源哈希绑定输入，删行模型说明该核不可约。

observed 中六份阶段文本来自原始评审运行。P12 文本只保留浏览器、几何、输出与像素观测行，略去 Inkscape 配置目录警告；P13/P14 文本保存完整标准输出。会变动的生成件如 PDF 可用脚本在 OUTPUT 中重建。

本包封装后在初评树和终验树各执行一次全部三个项目，六个子进程均退出 0。每次运行的实际标准输出和错误流写入 OUTPUT/阶段/项目/run.log；程序退出非零表示至少有一个项目未达到所选阶段的预期。
