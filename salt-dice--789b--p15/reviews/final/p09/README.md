# P15 独立界面复验附件

复验人 /root/p09，未参与本游戏实现。取样版本为 `3c068ceeca45f7b2fdea02c06b8047f0b8e62630`。从盐滩勘探项目根目录运行附件中的 `inspect_p15.py`。需要 Python 3.9+、Playwright Python 及其配套 Chromium；本次为 Python 3.12.14、Playwright 1.62.0 与 Chromium Headless Shell 151.0.7922.34。

```bash
python -m pip install playwright==1.62.0
python -m playwright install chromium-headless-shell
python path/to/inspect_p15.py
```

把最后一行的路径换为本附件脚本。已有适配浏览器可用 `CHROMIUM` 指定其路径。测试使用浏览器原生存储，虚拟 HTTP 源的每个请求均由项目中的静态文件答复，不需对外联网或启动监听。宿主需要允许 Chromium 创建本地进程通信套接字。脚本把结果输出至标准输出，截图默认在临时目录内生成并清除；附加 `--screenshots 输出目录` 可以保存两张。

`run.json` 为本脚本在上述冻结提交新鲜 Git 归档中的实际输出。本轮验证真实刷新恢复持仓 12、地区锁定与相同存档字节，三种方案的单手期望为 12.00、9.90 和 13.50。13 步航记在桌面回放后以 25 份达标；手机从第 2 步续航并刷新后能封存 6 份。另有三种坏文件和两种坏存档拒绝用例。截图记录的是 Chromium 桌面及模拟触屏宽度。
