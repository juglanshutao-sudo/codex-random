# P13 雾中插景 · 独立终验

**通过。** 初审中移动实心牌越过遮罩后仍可见的问题已关闭。新的会话能从原始深层和遮罩重算，旧操作路径会诊断裁切历史。评审者 `/root/bench`，冻结提交 `26a2456f76a60113415d645fff4a5237a22bb2b0`。核对冻结树 38 个文件的 Git blob；在 Python 3.12.14、NumPy 2.3.5、Pillow 13.0.0 上实跑。以下取 `r=/tmp/e463-bench-final`、`o=/tmp/e463-bench`。

**初审光线双向移动。** 直接使用初审的两份 JSON：不透明红牌 z=1，栅栏遮罩 z=2。执行以下命令，并将中间结果与从两张原图直接指定最终深度的结果相比较。

```sh
python -B depth_seams.py compose "$o/card.json" --holdout "$o/fence.json" --at 0 0 -o "$r/front"
python -B depth_seams.py edit "$r/front" --move card 2 --at 0 0 -o "$r/behind"
python -B depth_seams.py edit "$r/behind/session.json" --move card -2 --at 0 0 -o "$r/front2"
python -B depth_seams.py compose "$o/card.json" --holdout "$o/fence.json" --move card 2 --at 0 0 -o "$r/directb"
```

卡片前、后、复原的 PNG RGBA 依次为 (255,0,0,255)、(0,0,0,0)、(255,0,0,255)。后方的线性数组与直接合成完全相同，恢复后的数组和 PNG 像素也与初始成品完全相同。把 V3 裁切后的 merged 单独传给 compose 再移动会退出 2，指引使用 edit SESSION。对 V1 遗留的标准文件名 merged.deep.json.gz 也返回 2，并提示用原始层重建。

**真实操作情景与恢复。** 独立将包内原创站台会话复制到新目录，在 224×128 图像上操作：

```sh
python -B depth_seams.py probe "$r/pkg" 149 86 --move exit -4 --json
python -B depth_seams.py edit "$r/pkg" --move exit -4 --at 149 86 -o "$r/stn"
python -B depth_seams.py edit "$r/stn" --move exit 4 --at 149 86 -o "$r/stn2"
```

打开站台 PNG 可见前移后的牌面和支柱。像素 (149,86) 最初线性 alpha 为 0.07341547，前移变为 1，再次编辑恢复为 0.07341547。读取浮点数组、透明 PNG 和追踪记录，预演的所有步骤及 RGBA 差与实际编辑一致；恢复后的 28,672 个像素在两个表示中均与原版完全一致。在小样例上另执行 `edit "$r/behind" --move fence 3`，得到不透明红。用 `--add examples/one-ray.deep.json` 插入有雾的新层，像素为 (0.5,0,0.5,1)。另在单独复制的会话中向源文件追加三个字节，重开时报告 SHA-256 错误，返回 2，未留下半成品目录。

**剩余边界。** 无标记且已经改名的旧深图无法仅从像素推断原遮罩；此类历史输入仍依赖交付者保留原始层。站台为程序生成场景，另有解析单像素对照；未使用生产镜头、OpenEXR 或 Nuke 交换验证，也未测长片吞吐。支持范围内的全不透明面遮罩、会话移交及小场景编辑未发现阻塞项。
