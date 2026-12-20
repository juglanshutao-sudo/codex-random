# FDEEP-AD33-P11-R1 · 匿名播放与听记验收

用本机网页服务打开 [AB](../../listen.html?order=ab) 或 [BA](../../listen.html?order=ba)。从文件管理器直接打开时，先选择发行包的 audio/windows 文件夹，文件仅在本机读取。参加者可以按任意次序听、跨段、留空或导出。核对任意一段时，须先自然播完该段 A、B，再明确确认结束盲听。确认动作锁定全部六段的首次原话。后续文字另存为补记。

| 核查项 | 独立复验与开发回归所见 |
| --- | --- |
| 提前揭晓 | 基线在两种屏幕上均可零播放、零输入地揭晓。新版在确认前不请求具名演出谱，也不展示回到署名监听台的入口。即使 A、B 已播完，点一次核对后仍可取消并继续盲听。[基线原始记录](independent/baseline/summary.json) · [窄屏反例](independent/baseline/premature-ba.png) |
| 实际顺序与来源 | 新版分别保存请求和原生播放开始的全局序号，跨段、重放、中断和 404 都可追溯。AB/BA 六窗共 24 次实际加载与预期匿名 FLAC 一致。导出同时包含窗口、锚点帧与文件 SHA-256。[24 次实取资源](final-route-map.json) · [清单与 Git 文件校验](final-manifest.json) |
| 截断与换源 | 中间版的第 04 段收到前 30,000 字节也会跳到 9.21 秒并解锁。修复后，播放器先计算完整收包的 SHA-256；一致才用同一份字节播放。下载同时保留预期指纹、实收指纹和失败原因。[中间版反例、脚本与下载](independent/candidate-return.md) |
| 首次原话 | 首次确认后，六段的 A、B、共同声音原话均只读，空白保留。开发回归实际下载揭晓前后的 JSON，核对跨段草稿、只读字段、独立补记和重试事件。[揭晓前下载](browser/TECH_ONLY-ba-before.json) · [揭晓后下载](browser/TECH_ONLY-ba-after.json) |
| 源音与等时锚点 | 两份 174 秒母带扣除各自的环境声部后均与共享干声逐样本相等。独立解码 18 份 FLAC，各组等长，锚点均在第 192,000 帧（4 秒）进入。按对应增益从母带或原声裁取，最大 PCM 差为 0。[逐片解码](windows.json) |
| 浏览器与发行 | Chromium 156，桌面 1120×900 和窄屏 360×780 完成从匿名入口、播放、确认到本地导出。两端选中的 A/B 都自然播完 10.38 秒。发行目录从空目录重制，40 个文件逐字节相同。[浏览器回执](browser/browser.json) · [桌面盲态](browser/TECH_ONLY-ab-blind.png) · [窄屏揭晓后](browser/TECH_ONLY-ba-revealed.png) · [重制指纹](rebuild.json) |

## 被审版本

起始提交为 `2cb25abb990d5c673b575d37a2c48078cc350a00`，项目树为 `61f98b106aa60ab1292efde0f5596e4551d25089`。网页运行代码提交为 `71663467258767cb46e607d22cd8f243a05744fb`。首次打包修正的提交为 `e54446f165c0459a22d2428a8c0c482346f59fb0`，项目树为 `6e2dc8384a278b3ebe5ed71db15ebc446a244b75`。该版本因截断音频假完播退回。最终技术复验针对 `db3386408e501be22d20544615589071abd6f608`，项目树为 `603f190de162f3b4fb9a0c3c73c057a08b954016`。[独立初审](independent/initial-review.md) · [独立终审](independent/final-review.md)

## 本地复现

从本项目根目录运行。网页服务仅依赖 Python 标准库。技术复验使用 Python Playwright、系统 Chromium、NumPy、SciPy、FFmpeg 和 ffprobe。两个浏览器脚本使用本机随机回环端口；截图与导出中的 TECH_ONLY 文字是技术输入。

```sh
mkdir -p check
python3 -B src/serve.py --port 8765
```

在浏览器打开 `http://127.0.0.1:8765/listen.html?order=ab` 或 `http://127.0.0.1:8765/listen.html?order=ba`。复验脚本使用独立服务，可以另开终端运行。

```sh
python3 -B tests/blind_player.py --out check/blind
python3 -B evidence/r1/audit_routes.py . --require-blob > check/routes.json
python3 -B evidence/r1/audit_windows.py . > check/windows.json
python3 -B evidence/r1/audit_manifest.py "$(git rev-parse --show-toplevel)" db3386408e501be22d20544615589071abd6f608 . > check/manifest.json
python3 -B tests/rebuild.py --out check/rebuild.json
```

原主持人映射与采集口径见[操作单](../v3/listening.md)。播放器只记录浏览器媒体时钟，设备是否出声、听者是否辨认或理解场景需另行验证。静态发行包包含主持人答案，可自行查源；本次核验覆盖匿名入口的正常操作。本环境的受管 Chromium 在导航时阻止 file://，因此直开匿名页未作端到端通过判定。在允许的回环页面上单独启用同一文件选择逻辑，实际选择 18 个文件，B→A 两次自然播完 9.21 秒，Blob 与实收指纹相符。无需文件选择的本机 HTTP 入口已通过完整流程。[导航拒绝回执](local-file/navigation.json) · [文件读取组件实测](local-file/component.json) · [可单独重放的脚本](local-file/file_probe.py)

六人 V0 匿名参与和主持材料沿用工单交接，本轮不计入任何真人回答。厨房 V3 的固定模型指标仍为 4/17，旧版为 5/17。成品六窗的人耳辨认仍待验。
