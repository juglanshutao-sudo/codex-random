# 批次环境与写入边界

本批由独立主智能体 /root 执行 create_batch。计数目标为十六个项目。2026-12-02 UTC 获取的说明书内部修订为 4.1，源文件 Git blob 为 dcbebc77acdb76aee25c3ddecd55c4c16fb619ad；已读第 0—16 节及附录 C。初始交付基线为 1ae619a2ca54a976ea9fa0d289d1cafdba5eaf9b。规范登记入口为 lab/coordination。目标目录下没有适用的其他 AGENTS.md。GitHub 连接器可读，终端在沙箱网络授权下可读写 Git 远端。最初 /workspace 没有已检出的目标仓库，批次在独立的部分检出中工作，登记另用工作树。

原登记头 697d589 已被其他批次推进，最终从 c76c4c00ebb8fe01355681c9989a4397a1bb8425 登记，生成事务 0dffd3aa-51e5-4237-ae5f-53055af00402。登记提交 32cd6d53a5617be2646c89fa13524a3ee5bfcbd7，编号 1224—1239。GitHub 回读该提交的目录，确认 P01—P16 均存在。后续机制更换应保留历史并重新分号。

实际协作工具提供主智能体与六个并发子任务槽。项目源码写者各有单独目录，由 /root 串行处理登记、Git 和整合。设计专项 /root/design_reference 实际读取 codex-designer 的 feat/codex-wish-native，版本 8485e3bc873d5c6395afc0cfbcbae52560ca8ce3。可运行 Python、Node、系统 Chromium、GCC 与 FFmpeg，Python 内可导入 Playwright、NumPy、SciPy、Pillow 和 Matplotlib。设备是 Linux 云端环境。核心实验使用可再分发样本、合成总体或公开格式，具体条件见各项目。

- [说明书](https://github.com/juglanshutao-sudo/codex-random/blob/1ae619a2ca54a976ea9fa0d289d1cafdba5eaf9b/Codex_自主研发实验室_项目说明书_v4.md)
- [首次登记](https://github.com/juglanshutao-sudo/codex-random/tree/32cd6d53a5617be2646c89fa13524a3ee5bfcbd7/registry/20261202-386df166)
- [设计方法](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)
