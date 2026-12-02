# Catalog Mender 独立复验驱动

复核版本为 `67088ef58f44bc36be005751cc8e7305bbcc3f8a`，实测环境为 Linux 与 Python 3.12.14。进入本目录运行：

```sh
python3 -B check.py
python3 -B v3.py
```

驱动默认使用本目录向上三级的产品目录，适配 `<项目>/docs/reviews/P06-workflow-drivers/`。存放在其他位置时，可在任一命令末尾加入 `--project-root /path/to/project`，或设置 REVIEW_PROJECT_ROOT。正常执行结束返回 0，断言失败返回非零。使用普通 Python 模式以保留断言。输入与输出写入独立的临时目录，结束时清理。

check.py 独立生成西班牙语样本并重开输出，检查两类历史兼容问题及随附波兰语样例。v3.py 生成法语归档、恢复候选、人工确认与同源歧义的版本链。

完整检查还需 GNU msgfmt，本次版本为 0.23.1。驱动在 PATH 中查找 msgfmt，也接受 MSGFMT 指定的可执行文件，例如 `MSGFMT=/opt/gettext/bin/msgfmt python3 -B v3.py`。系统缺少 msgfmt 时，仍执行 PO 刷新、查询和审查，并输出 SKIP 说明编译和 MO 运行时检查未执行。显式指定的 MSGFMT 路径无效时退出失败。
