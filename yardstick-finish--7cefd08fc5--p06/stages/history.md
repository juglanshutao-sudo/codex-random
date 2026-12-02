# 阶段记录

## V0 · 手算能否重现

先写下反例与失败阈值，见 design.md。最小实验 stages/v0.py 以内置两组、四艇执行真实跨午夜时间差与有理数修正。运行 `python stages/v0.py` 得到两条等于 1800 秒的算式，退赛九圈和缺 PN 六圈均未成为共同圈数。输出保存在 [v0.txt](../evidence/v0.txt)。这一版依赖内置观测，无法直接核对现场 CSV，也未处理重复记录和并列后的跳号。

## V1 · 从原三张表到可复核的单场结果

新增 scoring.py 的关联、资格审查和精确排名，yardstick.py 提供命令行及回环网页服务。web/ 支持切换赛制、选择公布精度、导入本地 CSV、逐艇核对及双格式下载。examples/dusk/ 包含可修改的原表，evidence/dusk.csv 与 dusk.txt 为实际输出。

- `python -B verify.py` 七项通过。涵盖舍入半格、精度拆平、严格的日期、两组跨午夜、未知艇、全体搁置、重复主键、CSV 结构和由其他目录启动 CLI。记录见 [verify-v1.txt](../evidence/verify-v1.txt)。
- `python yardstick.py score examples/dusk --mode average --precision 1` 得到 4 艇计分、4 艇暂缓，前三位为并列 1、并列 1、3。普通三圈改为 3 艇计分。纸面第一条 FIN（Flint）在物理时间是第 3 条，修正后排第 4。
- `python -B verify_browser.py /tmp/yardstick-browser-check` 的实测 [记录](../evidence/browser-check.txt) 覆盖 1280×880、390×844。两种尺寸均选择 Paper Gull、查重复纸面行、打开错误表头提示、从文件恢复输入、给 Sea Glass 补 PN、看到共同圈数由 3 变 6、读取下载 CSV 确认 8 行与新冠军。
- 作者已打开三张 PNG 自检。桌面同屏可见并列、艇号、两个次序和凭据。手机页首可见切换赛制、计时精度和艇行；点艇后滚到凭据，算式和原始行完整可读。桌面 880px 高度的导出按钮需要向下滚动。

### V3 候选

目前批次示例中的 East Wind 含两条冲线。裁判只能修改输入副本删除一条再算，导出的有效成绩无法同时保存被驳回记录与理由。优先深化为可复播的裁决清单，用稳定的原行标识、理由和原始记录核对确认，保留被驳回行，对原表变化拒绝过期裁决。用同一争议样例验证「保留两条证据」与「共同圈数及并列整场重排」。在独立评审后决定 V2 修复和 V3 范围。
