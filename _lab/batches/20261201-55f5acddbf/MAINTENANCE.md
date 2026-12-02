# 批次展示维护

在仓库的完整工作副本中运行以下命令。脚本使用 Python 3.9 或更新版本，自身所在的位置决定默认仓库根目录。需要指定另一份检出时，追加 `--root 路径`。

```sh
python3 _lab/batches/20261201-55f5acddbf/gallery.py
python3 _lab/batches/20261201-55f5acddbf/gallery.py --check --require-all
python3 -B -m unittest discover -s _lab/batches/20261201-55f5acddbf -p test_gallery.py
```

生成器递归查找属于本批的 `project.json`，按类别和 P01–P16 槽位排列。每条记录附原始元数据的 SHA-256，并链接已存在于该检出的源码、运行说明、截图、审查和证据。元数据在嵌套项目目录也能被识别。运行命令的工作目录为对应项目目录。替换元数据、入口或审查文件后重新生成，再用 `--check` 检查生成结果。部分交付时运行 `--check` 可验证当前页面，最终合并时附上 `--require-all` 以检查 16 个槽位齐备。该检查核对记录覆盖度，各个项目的验证结论由其审查报告给出。

每份记录需要 `batch_id` 和 `slot`，推荐同时提供 `name`、`summary`、`category`、`status`、`version`、`mechanism`、`entry`、`run`、`evidence`、`reviews`。类别使用说明书中的 A–G。入口和证据等路径可相对于项目目录或仓库根目录。独立审查报告也可保存在本目录的 `reviews/P01*.md` 至 `reviews/P16*.md`。同一槽位的重复元数据、与槽位不一致的目录名和失效的文件入口会使验证失败。

## 汇入总目录

各项目的规范来源是对应目录的 `project.json`。共同登记将默认分支的 `_lab/catalog/build.py`、`_lab/catalog/README.md` 和 `_lab/catalog/projects.json` 分配给批次 `20261201-c345d13252` 维护。已实读默认分支 3f24f05 的生成器。将项目置于根目录；在包含最新保存记录的检出上运行 python3 _lab/catalog/build.py，再运行同一命令附 --check，并核查 projects.json 中的本批项目目录、状态与版本。本页可作为总展示的批次入口。

[公共入口归属记录](https://github.com/juglanshutao-sudo/codex-random/blob/lab/coordination/registry/20261201-c345d13252/integration.md)

## 发布核验

在具有 Git 历史的完整检出中运行以下命令。第一条命令核对已复验的源码、证据与评审版本。第二条从固定版本展开项目到临时目录，执行所有命令并保存一份新的实测记录。依赖版本列在 verification.json，包括 Chromium 与 Playwright，浏览器测试会在本机回环地址启动服务。

```sh
python3 -B _lab/batches/20261201-55f5acddbf/verify_release.py
python3 -B _lab/batches/20261201-55f5acddbf/run_checks.py --output /tmp/55f5-retest.json
python3 -B _lab/catalog/build.py --check
```
