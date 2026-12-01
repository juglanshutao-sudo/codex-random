# P07 · 节目响度交接 · 独立工作流复核

目标为后期交付人员逐条复核节目音轨、生成可以交接的退回清单。项目 programme-level--891262b57f--p07，提交 `7a392e184db5d024fac668ad84e8b4296b7b9ada`。审查者 `/root/review_workflows`，未参与项目实现。2026-12-01，Linux，Python 3.12.14、Debian FFmpeg/ffprobe 7.1.5。逐个核对 git ls-tree 对应的 blob 后在独立复本运行。

阅读 ledger.py 的音频序号和容器序号映射，FFmpeg astats/loudnorm 读取、目标边界、异常分类和输出事务。执行 `python -B ledger.py examples/delivery.csv examples/profiles.json ../../sample07`，退出 1，原始结果为 `7 tracks | 2 PASS | 5 HOLD`。实际读取 tracks.csv、exceptions.csv 与 ledger.json。退回清单确有五行，分别涵盖电平低、缺轨、数字静音、门限下信号和超真峰值。执行 `python -B test_ledger.py` 得到 3 tests OK。`python -B reference_check.py` 产生 libebur128 对照，幅度 0.1 时 -23.01054 / -23.05 LUFS，0.01 时 -43.01034 / -43.05 LUFS，静音两者均无积分结果。

独立构造含视频的 Matroska，将样例的两条音轨倒序复制，视频放在 0 号流。命令 `ffmpeg -f lavfi -i color=c=blue:s=32x32:r=4:d=8 -i examples/media/harbor-ident.mka -map 0:v:0 -map 1:a:1 -map 1:a:0 -c:v ffv1 -c:a copy -metadata:s:a:0 language=zxx -metadata:s:a:1 language=eng video-first.mkv`。再用 check07.py 对该文件建立清单并从公共入口运行。原始记录为 `dialogue PASS 2 eng -23.01 []; ME HOLD 1 zxx -43.48 ['LUFS_LOW']; error HOLD None None None ['INVALID_ROW']`。两条有效音轨与原件的积分响度、真峰值分别相等。日期 2026-12-32 仍留在需要复核的行中。

单列的 0.5 LU 精确容忍边界与最高真峰值恰好等于实测值时，得到 `1 tracks | 1 PASS | 0 HOLD`，退出 0。去掉 profile 的必要字段后退出 2，诊断 `invalid profile fields: 'broadcast'`，没有交付目录。

结论 PASS。未发现需修订的核心工作流问题。合成音频和单机 FFmpeg 版本覆盖了交接契约、测量与轨道映射，未进行广播机构仪表认证或真实客户验证。
