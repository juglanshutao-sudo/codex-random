# Grade Parcel 独立复验驱动

复核版本为 `5d2944e7b81d9797a48ca575af9ea6d4ddd57476`，实测环境为 Linux 与 Python 3.12.14。进入本目录运行：

```sh
python3 -B check.py
python3 -B v3.py
```

驱动默认使用本目录向上三级的产品目录，适配 `<项目>/docs/reviews/P08-workflow-drivers/`。存放在其他位置时，可在任一命令末尾加入 `--project-root /path/to/project`，或设置 REVIEW_PROJECT_ROOT。正常执行结束返回 0，断言失败返回非零。使用普通 Python 模式以保留断言。输入与输出写入独立的临时目录，结束时清理。

check.py 离线生成两种等价命名空间写法及三镜头 BOM/CRLF 表，验证侧车、哈希、大小写撞名和下游读取。v3.py 依次核验原件、侧车参数变化、同步改写清单、额外文件，以及自制 v1.01 校色在单个像素上的作用。

完整复验需要可导入的 PyOpenColorIO，本次使用 2.5.1。可在独立 Python 环境安装 `python3 -m pip install opencolorio==2.5.1` 后执行。缺少该库时仍执行 XML、命名空间、清单、收件复验和原件对照，输出 SKIP 说明未执行 OCIO 读取或像素比较。读取器对厂商备注的提示属预期行为。
