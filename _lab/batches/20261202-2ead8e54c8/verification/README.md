# 复核整个批次

从此仓库根目录，或只含本批作品的解压目录运行以下命令。

```sh
python _lab/batches/20261202-2ead8e54c8/verification/check_files.py
python -m http.server 8000 --bind 127.0.0.1
```

浏览器打开 `http://127.0.0.1:8000/_lab/batches/20261202-2ead8e54c8/index.html`。展厅在本地提供筛选和示例，无须外部服务。P11 需另在其目录运行 `python serve.py`。无浏览器时可读[运行表](../gallery.md)，单独打开 PDF、CSV、图片与 JSON。

`files.sha256` 列出发布项目中的源码、样例、演示、元数据和审查记录。各项目的 V0–V3/V4 历史清单对应获评时的版本。P06、P11、P16 在 `evidence/reviewed-stage/` 另附发布前的文档字节及可从当前版本直接核对的阶段清单。

有 Python Playwright 和系统 Chromium 的 Linux 可复跑 24 条 CLI 与七个网页的入口抽查。结果写入自选的新文件，测试在临时副本执行。宿主管理策略可禁止直接打开 file://，本机 HTTP 的验证独立进行。

```sh
python _lab/batches/20261202-2ead8e54c8/verification/smoke.py . /tmp/lab-smoke.json
```

[跨项目抽查结果](smoke.json) · [第三方资料与使用范围](sources.md)
