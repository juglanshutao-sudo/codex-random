# 核查环境与保存路径

- GitHub 仓库为 juglanshutao-sudo/codex-random。初次取得的默认分支头为 1ae619a2ca54a976ea9fa0d289d1cafdba5eaf9b。v4 文件的 Git blob 为 dcbebc77acdb76aee25c3ddecd55c4c16fb619ad，正文第 0 至 16 节对应内部修订 4.1。
- 独立稀疏工作树从默认分支开始，另设登记 worktree。初始索引与暂存区均无本批修改。默认分支对应路径没有祖先 AGENTS.md，其他既有作品内的局部指令和代码未作改动。
- 登记以 lab/coordination 上 registry/README.md 的协议执行。第一次基线 697d5898b1570c89038061b6f876ab156314854d。其他团队推进共同分支时，普通推送三次被拒；重新读取新增机制、目录及序号后，16项事务在 de2e237985 的基线上成功，远端回读 661c90f37d8c45c8acb2a61545ff7936d5497216。初始选题事件保留在各槽位同级 events/ 中。
- 执行环境为 Debian 13 x86-64、Python 3.12、GNU Make 4.4.1，提供 GCC、Chromium、FFmpeg、Poppler。核验用 Bison 3.8.2、Clang/LLVM 19.1.7、CRoaring 及其 Python 绑定可在独立用户工具目录使用。各项目运行条件以各自 README 为准。
- 最高并发为主会话及六个子任务。研究、查重和设计的阶段成果在 discovery/。所有项目写入范围独立，Git 操作由批次主会话串行执行。真实物理打印和人类观众体验需要另外取得观察数据。
