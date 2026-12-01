# P07 · 节目响度交接 · 独立工作流复核

目标为后期交付人员逐条复核节目音轨、生成可以交接的退回清单。项目 programme-level--891262b57f--p07，提交 `7a392e184db5d024fac668ad84e8b4296b7b9ada`。审查者 `/root/review_workflows`，未参与项目实现。2026-12-01，Linux，Python 3.12.14、Debian FFmpeg/ffprobe 7.1.5。逐个核对 git ls-tree 对应的 blob 后在独立复本运行。

阅读 ledger.py 的音频序号和容器序号映射，FFmpeg astats/loudnorm 读取、目标边界、异常分类和输出事务。执行 `python -B ledger.py examples/delivery.csv examples/profiles.json ../../sample07`，退出 1，原始结果为 `7 tracks | 2 PASS | 5 HOLD`。实际读取 tracks.csv、exceptions.csv 与 ledger.json。退回清单确有五行，分别涵盖电平低、缺轨、数字静音、门限下信号和超真峰值。执行 `python -B test_ledger.py` 得到 3 tests OK。`python -B reference_check.py` 产生 libebur128 对照，幅度 0.1 时 -23.01054 / -23.05 LUFS，0.01 时 -43.01034 / -43.05 LUFS，静音两者均无积分结果。

独立构造含视频的 Matroska，将样例的两条音轨倒序复制，视频放在 0 号流。命令 `ffmpeg -f lavfi -i color=c=blue:s=32x32:r=4:d=8 -i examples/media/harbor-ident.mka -map 0:v:0 -map 1:a:1 -map 1:a:0 -c:v ffv1 -c:a copy -metadata:s:a:0 language=zxx -metadata:s:a:1 language=eng video-first.mkv`。再用 check07.py 对该文件建立清单并从公共入口运行。原始记录为 `dialogue PASS 2 eng -23.01 []; ME HOLD 1 zxx -43.48 ['LUFS_LOW']; error HOLD None None None ['INVALID_ROW']`。两条有效音轨与原件的积分响度、真峰值分别相等。日期 2026-12-32 仍留在需要复核的行中。

单列的 0.5 LU 精确容忍边界与最高真峰值恰好等于实测值时，得到 `1 tracks | 1 PASS | 0 HOLD`，退出 0。去掉 profile 的必要字段后退出 2，诊断 `invalid profile fields: 'broadcast'`，没有交付目录。

结论 PASS。未发现需修订的核心工作流问题。合成音频和单机 FFmpeg 版本覆盖了交接契约、测量与轨道映射，未进行广播机构仪表认证或真实客户验证。

## 最终独立复核 · 2026-12-01 · PASS

最终候选 `33fad22de0d88738a9680ad940a7f1a8d974c1bd`，从核对 Git blob 的新复本运行。此前版本通过，本轮新核对重交文件身份和超限发生的时间及声道。于本项目根执行：

```sh
python3 -B -m unittest discover -q
python3 -B verify_release.py
python3 -B ledger.py examples/delivery.csv examples/profiles.json "$(mktemp -d)/handoff"
python3 -B reviews/P07-probe.py
```

9 项测试通过，样例仍为 7 轨 2 PASS/5 HOLD，退出 1。项目实验中右声道三个独立事件在 [0.3,0.4)、[0.7,0.8)、[1.0,1.037) s，原始采样峰值 −3.274740 dBFS、整轨真峰值 −0.26 dBTP。2.2 s 处用累计峰值得到幅度 0.999，而分窗重置后的局部值已回到 −19.999943 dB。

独立探针用标准库生成 1.125 s 的双声道 48 kHz PCM。三次交付使用相同文件名，均为 216044 字节。首次真峰值 −18.42 dBTP，重跑记录 unchanged；等长替换后实测 −0.26 dBTP，原始结果 `replaced ['SOURCE_REPLACED','TRUE_PEAK_HIGH']`，每次的报表摘要都与独立的 hashlib 文件摘要相同。在左声道 0.153–0.168 s 和右声道 0.755–0.776 s 单独植入短音，复听窗口分别为 `(0.1,0.2,[1])` 与 `(0.7,0.8,[2])`；peak-events.csv 恰有两行。此验证覆盖稳定文件、该 FFmpeg 构建、人工信号和文档承诺的 100 ms 复听窗口。未检验外部广播认证设备。

签署：独立工作流审查者 `/root/review_workflows`，未参与实现。
