# 第一轮独立复现与反例

被审提交 `23b7e9f85041032813f03c844af9cb49e4de0f45`。独立评审人 /root/repro。只读 git diff 核对该项目无工作树差异，按 git ls-tree 文件清单逐文件核对 blob 哈希，复制到临时目录运行。以下命令从项目根目录执行。独立检验见 [reproduction_check.py](reproduction_check.py)，以 `python -B reviews/reproduction_check.py` 运行。

查阅 experiments/protocol.md、references.md 的整步谐振闭式解、thermostat.py 的离散协方差、采样及稳定性分类。用 README 的 48 格配置执行 `python -B thermostat.py --gamma .25,2 --dt .1,.5,1,1.99,2,2.1 --stiffness 1,4 --steps 4096 --burn 1024 --chains 24 --out replay.json`，得到与 evidence/scan.json 逐字节一致的文件。`python -B -m unittest -q` 的 6 项均通过。

独立检查取质量 3、刚度 4、热能 2、步长 1、γ=0.7。按有理数算得 h²k/m=4/3，闭式动量比值分别为 2/3 与 3/2；两项固定点误差均小于 1e-12。另用四条链各 20 个记录步，从物理单位单链 p² 的均值重算标准化动量，得到 0.6755577330 与 1.3505477511。小样本仅用于核对文件及单位换算。

待修问题：设置 `--mass 98 --stiffness 8 --dt 7`，两种分裂均报 unstable。换作 `--mass 75 --stiffness 12 --dt 5`，均报 unresolved_precision。两组均精确满足 h²k=4m，因此应报 boundary。原因是分别开方再相除相乘得到的 hω 为 2.0000000000000004 或 1.9999999999999996。验收应在这两组及其相邻可表示步长上，用给定参数的精确关系区分临界与超界；临界与超界均跳过抽样。登记网格为单位质量，原研究数字可复现。
