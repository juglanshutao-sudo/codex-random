# 本批目录

仓库统一目录由 [公共生成器](../catalog/build.py) 从当前整合树生成。本目录只展示批次 20261202-c7a91 的已保存项目，记录每项的 Git 树、规范元数据来源、运行和审查入口。开发中的工作分支保留当时可见的快照。

在已提交本批改动的检出中运行以下命令。指定其他分支或提交可以重建相应时点的记录。

```sh
python3 _lab/catalog-c7a91/build.py --ref HEAD
python3 _lab/catalog-c7a91/build.py --ref HEAD --check
```

[历史机制摘要](historical.json) 是登记前针对默认分支 36bfbe02 的 63 个旧项目逐项核对后保存的查重依据，含来源 README 的 blob ID。
