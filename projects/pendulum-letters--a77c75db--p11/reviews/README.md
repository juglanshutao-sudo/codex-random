# 摆写信笺 · 研发与审查记录

负责人为 /root/p11。本批从提交 [f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9) 的项目子树 `d0315ecf8ee85fb3e2d55adddbaddcf00447890c` 建立干净副本，执行了 3 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P11.json)

调整两个阻尼摆、十二段抬落笔和三版相位套印，可保存谱本、复演并导出 3000×2100 明信片。实测带制表符的旧题名迁移后保留频率与笔段。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[独立功能与交付审查](functional.md)|/root/visual|[8cfaed5f](https://github.com/juglanshutao-sudo/codex-random/commit/8cfaed5f7d8c87399ab8e6e7f54f134a16c8c179)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|
|[先看截图的独立视觉观察](visual.md)|/root/visual|[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|

## 开发演进

- **V0**　比较 24、60、120 Hz 的采样误差。120 Hz 中点最大误差为 0.09219，断笔空档两端保持分离。
- **V1**　贯通双摆调谐、十二段抬落、套印、倒带、本地保存、动作谱和图版导出。
- **V2**　独立评审用真实剪贴板复现含制表符信题刷新丢稿。统一编辑、缓存、旧 JSON 的清理规则，输入即存，实测保留 0.510 Hz 和原笔段。
- **V3**　增加笔段状态、触纸时长、六倍速与信面双向导航。手机触屏和键盘、八项模型测试通过，并可将复演终点与图版核对。

## 复验与适用范围

纸上轨迹是数学模拟，图版使用设备字体。浏览器本地存储只在相同来源内生效，可用谱本文件移交。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python3 -m http.server 8080 --bind 127.0.0.1  # 在浏览器打开 http://127.0.0.1:8080/
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
