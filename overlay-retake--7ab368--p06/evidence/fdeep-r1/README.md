# FDEEP-7AB368-P06-R1 复验材料

批次 `20261202-7ab3684e07cb`，项目 P06。基线 main 为 `2cb25abb990d5c673b575d37a2c48078cc350a00`，项目树为 `c787bae74e28754471ca2575081667a9df52f38b`。这组作者检查供 fairy 对隔离分支独立复验。

## 样本与读序

| 样本 | 第一章 | 第二章 | 总时长 | EPUB 字节 |
|---|---|---|---:|---:|
| 基线部分包 | 5 个获准定位，共用含 3 段撤下台词的原轨 | 原轨 3 段 | 9.545 s | 66,119 |
| [兼容部分包](partial.epub) | 5 个独立文件，6.315 s | 原轨 3 段，3.230 s | 9.545 s | 59,196 |
| [兼容完整包](full.epub) | 10 段，12.675 s，包括新录的 15 metres | 4 段，4.475 s，包括 1 段录入的新指令 | 17.150 s | 117,297 |

部分包中第一章的三个禁止区间分别为 [2.445, 4.825)、[5.980, 8.120)、[9.785, 11.625) 秒。完整包按编辑裁决复用了中间区间的两个提示语，逐一按新顺序核对；其中应撤下的是旧数字句和旧整句指令。第二章完整包须保留原来三个定位，并在正确位置插入新版指令。两版均逐字节对照默认稿的正文和目录 XHTML，并核对书脊、manifest、SMIL、ZIP 路径与分章及全书时长。

[部分映射及源定位](partial-report.json) · [完整映射及源定位](full-report.json) · [原始基线部分包](../v1-demo/draft.epub) · [原始补录裁决](../../examples/editor/decisions.json)

第一版实验把五个获准段切成了独立 MP3，同时写了显式 `clipEnd`。在本次 Linux 虚拟机里，虽然三个旧波形都消失，跨章时却漏了第二章。Foliate 3.1.1 的播放器可从同一音轨的 `timeupdate` 和 `ended` 两个事件发起前进；日志出现活动段索引失效。最终导出为独立文件省略可选的 `clipEnd`，以 EOF 结束；报告和 OPF 时长仍来自解码样本数。保持连续的音轨仍使用原 SMIL 裁点。[首版原生波形记录](native/intermediate/explicit-end-partial.json) · [阅读器日志摘录](native/intermediate/reader-excerpt.txt)

## 本地重跑

在项目根目录执行。使用库中已有的 EPUB、裁决和新录音。波形核对脚本启动时验证六个输入的 SHA-256。生产导出需要 Python、lxml、FFmpeg 和 ffprobe；波形核对另需 NumPy 和 SciPy。

```sh
python -B tests/verify.py
python -B tests/physical_bounds.py
python -B retake.py examples/narrated.epub examples/revised.epub partial-listen --foliate-clips
python -B retake.py examples/narrated.epub examples/revised.epub full-listen --foliate-clips --decisions examples/editor/decisions.json
python -B tests/foliate_audio.py partial evidence/v1-demo/draft.epub  # 预期退出 1
python -B tests/foliate_audio.py partial partial-listen/draft.epub
python -B tests/foliate_audio.py full full-listen/draft.epub
python -B retake.py examples/narrated.epub examples/revised.epub partial-edit
cmp partial-listen/pickup.csv partial-edit/pickup.csv
cmp full-listen/pickup.csv evidence/v3-demo/pickup.csv
java -jar /path/to/epubcheck.jar partial-listen/draft.epub
java -jar /path/to/epubcheck.jar full-listen/draft.epub
```

每个目标按 SMIL 播放序列在 16 kHz 解码后，与独立源素材的指定整段做归一化互相关，要求至少 0.985。另对归档所有已登记音轨及按书脊拼接的解码序列滑窗搜索撤下的完整波形，要求所有匹配低于 0.70。对照会检查包中所有成员均有归属，按内容查找旧共享资产副本。普通导出用相同输入重建的两本 EPUB 与库中基线逐字节相同。两版兼容包的录音清单与基线源码在相同输入上导出的清单逐字节相同。库内 V1 历史清单早于完整补录流程，列数较少。

[基线失败记录](red-archive.txt) · [部分包逐段结果](green-partial-archive.json) · [完整包逐段结果](green-full-archive.json) · [边界与 EPUBCheck 结果](checks.txt)

## Foliate 3.1.1 原生播放复跑

在独立 Ubuntu 24.04 Linux 桌面或虚拟机中运行，使用普通用户和正常的 WebKit 沙箱。安装 Ubuntu 的 `foliate=4.~really3.1.1-1`、`bubblewrap at-spi2-core python3-pyatspi gstreamer1.0-plugins-good gstreamer1.0-libav xvfb xauth xdotool dbus-x11 pulseaudio pulseaudio-utils ffmpeg fonts-dejavu-core`。先取得与原生对照工单相同的界面驱动，然后可断网运行。每次为新目录启动独立阅读器会话，在原生 Narration 面板播放，录制该会话的 PulseAudio monitor。

```sh
gh api -H 'Accept: application/vnd.github.raw+json' \
  'repos/juglanshutao-sudo/codex-random/contents/_lab/fairy-foliate-gate-20261204/controls.py?ref=9d8476786dcce40766a9a560a1f4580ad7876c10' > /tmp/foliate-p06-controls.py
bash tools/foliate_capture.sh evidence/v1-demo/draft.epub native-red /tmp/foliate-p06-controls.py
bash tools/foliate_capture.sh evidence/fdeep-r1/partial.epub native-partial /tmp/foliate-p06-controls.py
bash tools/foliate_capture.sh evidence/fdeep-r1/full.epub native-full /tmp/foliate-p06-controls.py
python tests/foliate_audio.py partial evidence/v1-demo/draft.epub --capture native-red/sink.flac --expect-baseline-gaps
python tests/foliate_audio.py partial evidence/fdeep-r1/partial.epub --capture native-partial/sink.flac
python tests/foliate_audio.py full evidence/fdeep-r1/full.epub --capture native-full/sink.flac
```

原生检查在实际音频输出里按顺序找每条参考录音中心 60% 的波形，阈值为 0.75，以容纳阅读器在定位边缘的切换。另扫描完整撤下区间，在基线要求三处都出现，兼容包要求全部低于 0.70。保留版本信息、面板交互记录和 FLAC 可重新计算匹配。[fairy 提供的原生 A/B 对照](https://github.com/juglanshutao-sudo/codex-random/actions/runs/47442462724)

## 作者原生复验回执

Ubuntu 24.04 x86-64，Foliate 3.1.1（包 `4.~really3.1.1-1`），WebKitGTK `2.52.6-0ubuntu0.24.04.2`。本机容器里的 WebKit 无法创建嵌套命名空间。录音取自无网卡 QEMU Linux 虚拟机里的原生 GTK/WebKit 阅读器，使用普通用户、软件图形渲染与独立 PulseAudio 输出。三本书均从原生 Narration 面板的 Play 控件启动。保留了按键时间、阅读器版本、EPUB 指纹和未裁剪 FLAC。

| 原生录音 | 按序检测到的目标 | 撤下波形在整个输出中的最高相关值，按原区间顺序 |
|---|---|---|
| [基线结果](native/red/result.json) · [FLAC](native/red/sink.flac) | 8/8，同时播出已撤台词 | 0.99857 / 0.99861 / 0.99653 |
| [兼容部分结果](native/partial/result.json) · [FLAC](native/partial/sink.flac) | 第一章 5/5，第二章 3/3，最低 0.99562 | 0.33415 / 0.30298 / 0.37076 |
| [兼容完整结果](native/full/result.json) · [FLAC](native/full/sink.flac) | 14/14，最低 0.99559，新数字句 0.99827 | 旧数字句 0.34054，旧整句指令 0.41208 |

完整录音中，约 25.896 秒处匹配新录 “The mark is 15 metres high.” 的中心窗口。部分包从 Pier 顺序进入 Cabin 并播完三个原段落。导航检查另解析 TOC 的 Pier、Cabin 链接，确认都指向原书脊位置。这里验证了阅读器的实际跨章播放、目录资源和链接目标；未另测点击目录菜单及视觉高亮。软件仿真中逐文件切换产生可闻停顿，完整稿从第一段到末段约 31.5 秒，净配音 17.150 秒。此间隔和以上播放结果均限本实验环境。

三次录音使用相同的控件驱动及样本。最终候选延长了点击后的采集时长，覆盖慢机器的跨文件等待。截图取样只用于确认播放控件。日志中的 WebKit 字幕、渲染和页面高亮信息已随录音保存。fairy 对本分支的独立复验仍待完成。
