# 开工基线

本批唯一标识为 20261202-f3af00c7，模式 create_batch。独立主智能体 /root 负责本批登记、归属、串行 Git 写入与整合。工作分支 lab/20261202-f3af00c7。本批通过不同的负责人上下文按槽位分波执行，宿主可同时运行主智能体及六个子智能体。

读取了 GitHub 现行说明书，Git blob dcbebc77acdb76aee25c3ddecd55c4c16fb619ad，版本 4.1。开始时 main 指向 1ae619a2ca54a976ea9fa0d289d1cafdba5eaf9b，lab/coordination 指向 697d5898b1570c89038061b6f876ab156314854d。分支引用、项目目录、登记目录均没有本批标识。新建隔离的稀疏检出与单独的登记工作树，初始分支检出后暂存区与工作区干净。仓库仅在另一作品目录设有 AGENTS.md。

首次查重读取统一索引的 1,183 个唯一路径，以及 70 批共 1,120 条槽位登记。目录集合与 main 的实际项目位置一致。catalog/build.py 对既有数据的基线检查发现部分旧记录来源哈希或版本过期，目录数和顺序一致。最终整合须在最新 main 的项目元数据上重建索引。远端登记有并发写者，事务依据写入当时的远端头重新判断。

环境为 Linux x86-64，Python 3.12.14、Node 24.22.3、GCC 14.2。可运行 Chromium、Playwright、NumPy、SciPy、Matplotlib、Pillow、ffmpeg、pdftoppm。GitHub HTTPS 网络权限已实际用于读取和创建本批工作分支。视觉研发依据见 design-sources.md。各项目具体运行依赖见各自说明。
