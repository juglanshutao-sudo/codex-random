# 项目记录

## V0 · 四格归并实验

目标与否证条件在 [冻结说明](v0/目标.md)。同一共有底稿，两人都改 word.A 与 I.1，另各自改一行。交换分稿顺序仍取同样两行，并逐字保存两个格位的三方原文。见 [运行输出](evidence/v0-run.json) 和可独立重跑的 `v0/spike.py`。V0 未处理全诗的依赖关系。

## V1 · 离线校稿台和读本

从共有底稿分出带 SHA-256 基线身份的可编辑 JSON。导入时逐格三方归并，双改同文联合署名，双改异文留下三个原文和稳定格位。人工选稿或改写带裁决者记录，撤销保留撤回文本。以提交整格为粒度，保障任一版本的原句可查看。会话重开时重新验证数据，定稿后逐行输出并可另开下一轮。

- 将 46 格（六词、一种收束式、三十九行）放入真实的一轮合写，得到四个待决格。选定 bell 后另现三处已采诗句仍以 horn 收尾。编辑者逐格修复再定稿。
- 重开保存的会话再次导出，基线、会话、报告、纯文本、阅读页五项字节一致。初始化、分稿、外部编辑、错误分稿、归并、选底稿、撤销及拒绝未定稿见 [8 项自检](evidence/selftest.txt)，其中含单格 9 组组合及逆序导入。全流程见 [操作记录](evidence/v1-run.txt)。
- 局限有每轮两名来稿作者和三种收束式，作者名不验证身份，异常退出可能留下显式锁文件。尚未做真实课堂、多人跨设备同步和实际纸张试印。

## 印本设计与实图查验

采用已调研的 [设计方法](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/design-methodology.md)。以完整原诗首节为材料，为同一页面绘制下列四种排法，并打开 [四案实图](evidence/layout-studies.png) 比较。

|组织方式|实图发现|选择|
|---|---|---|
|连续单栏|第一节和第二节连续读很快，视觉上很难找回换节处。|保留给纯文本导出中的分段阅读。|
|并排双节|能横向比较相同序数的词尾，两列都挤出额外折行，改变诗的呼吸。|舍去双栏。|
|异文校订本|首行的底稿与两种修改一眼可见，单独一行占了近一页。|将这项需求留在终端 show，长诗印样另作阅读版。|
|分节读本|节号独占窄侧栏，诗句起点和句尾完整，页脚提供全诗首轮词序。|选为成品。第 1 页排 I–III 并给诗题与署名，第 2 页排 IV–VI 和 Envoi。|

Chromium 将实际交付的 HTML 打印成 [两页 A5 PDF](evidence/reading.pdf)，再按 1.25 倍光栅化，查看 [第一页](evidence/print-1.png) 和 [第二页](evidence/print-2.png)。初样的 Envoi 字样接近第一句，PDF 文字提取时落在同一文本行。将节号栏从 9 mm 加宽到 13 mm，再次渲染、打开并提取，39/39 原句各自在预期页独立出现一次。两页同一基线、署名可读，末三行完整。[渲染记录](evidence/render.txt)

另在 1120×900 屏幕视口打开同一读本，再切至 390×844。查看 [桌面实图](evidence/reading-desktop.png) 和 [窄屏实图](evidence/reading-mobile.png)，确认桌面显示分纸页，窄屏诗题可换行、单栏无水平溢出。图像对应 CLI 定稿后的阅读页；终端裁决、撤销与重开另以命令记录复验。可用 `python examples/render.py examples/edition proof --check-sample` 检查实际 PDF 的示例页数与全部原句。

## V2 · 修正真实纸张编号

独审的 18 行长从句输入通过形式校验，但导出三张纸的页码依次是缺号、1 / 2、2 / 2。先用 [回归检查](examples/check_pagination.py) 读取原始独审 PDF，三页均失败。[修前证据](evidence/v2/before.txt)

将印本物理页码交给 CSS Paged Media 的 page/pages 计数器，两段编辑分区各用节名。每条印刷诗行的侧栏提供稳定格号，供换页后定位。实际打开两张短稿和三张长稿光栅图。短稿页码为 1 / 2、2 / 2；长稿为 1 / 3、2 / 3、3 / 3，三页起点为 I.1、II.1、IV.1。分别按版面坐标、格号重组换行文字，两稿各 39 行顺序和内容相符。重新打开两份会话，五个定稿文件逐字节一致。实测 Chromium 156；未验证各浏览器的印刷页边框支持。[短稿](evidence/v2/short/reading.pdf) · [长稿](evidence/v2/long/reading.pdf) · [长稿提取记录](evidence/v2/long-check.txt) · [阶段快照哈希](evidence/v2/SHA256SUMS)

独立复验命令依次为 `python examples/pagination_fixture.py new-fixture`、`python examples/render.py new-fixture/long new-proof`、`python examples/check_pagination.py new-proof/reading.pdf new-fixture/long/baseline.json`。将 long 换为 short 可检验原诗短稿；新目录须未被占用。

## V3 · 从裁决追到原诗与异文

独审建议把词尾、收束式裁决与原诗联查。V2 的 status 能定位三处失配，show 一次只看一格。对同一份中间稿实际运行 V2 的 collate 请求，CLI 返回缺少入口，保存了 [修前反馈](evidence/v3/before-entry.txt) 和 [旧诊断](evidence/v3/before-status.txt)。

V3 的 collate 读取原会话，从共有形式方案、两位作者各自的有效方案、当前采用方案求关联格位的并集。一次 `collate … word.A` 命令列出 9 格、36 份读法，其中当前方案 7 格、历史收束式独有关联 2 格。II.2、IV.5、VI.6 的当前原句与 Kit 的 horn 仍一致，旁边同时标明当前词位要求 bell 和该行前后邻句。选定不同收束式时，A 在 VII.1 的角色可从历史关联改为当前行内词。对校 HTML 中的九个格号支持键盘跳转；分别在 1120×900 和 390×844 下用键盘选中 IV.5，并打开实图查看，表格及邻行能在窄屏内换行。[桌面](evidence/v3/desktop.png) · [窄屏](evidence/v3/mobile.png) · [键盘记录](evidence/v3/visual.txt)

改写三行后对校显示 0 处待修，改写者与两位作者当初的原文仍然可见。定稿档案重新打开后，对校 JSON 完全一致，五个定稿输出逐字节相同。新旧场景共 12 项自动测试通过。最终入口再次跑长、短夹具，其导出 HTML 与实际送印版本逐字节一致，重新从两份 PDF 还原全部 39 个格位。[前后实录](evidence/v3/after-run.txt) · [最终测试](evidence/v3/selftest.txt) · [长短最终检查](evidence/v3/final-pagination.txt)

V3 对校范围是当前合稿轮次。重新发稿的基线保留署名；更早轮次的候选原文需打开该轮会话。输入中未决字词和未决收束式会在对校中标明。自动诊断是写作约定的文本匹配，人工裁决负责诗义与改写。测试使用两名虚构署名；真人 workshop、实际打印机和跨设备协作仍未实测。
