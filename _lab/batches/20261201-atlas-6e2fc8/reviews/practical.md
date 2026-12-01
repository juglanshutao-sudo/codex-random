# 跨版读报与语料移轴独立复核

评审 /root 为批次协调者，未参与 P05/P06 程序或夹具实现。V1 实现固定在 583407d8567ca927aa8336a317ef2751e07ea692。Python 3.12.14，Linux。目录中的 practical_probe.py 以交付仓库根目录为工作目录。

## P05

已运行 8 项作者测试，并用 verify_public.py 对实存公开报刊核对，DIVL10 涵盖两个页面、5 个块、340 行及 3,154 个 OCR 词元。人工阅读 METS 文件树、ALTO 解析和输出逻辑。额外在 ARTICLE 放入 fptr(bell)、子 CAPTION(market-block)、fptr(lead)。V1 退出 0，但实际次序为 bell、lead、market-block，与 XML 中三个连续元素次序不符。影响混合嵌套文章的阅读顺序及引用位置。P05-ORDER 交负责人修正，须重跑同一输入及馆藏样本。

## P06

已运行 verify.py 的五组检查，核对源、目标 EAF 和 mapping。独立探针将第二片段移至无标注时段，并在第一份 HEADER 添加名为 session-note 的 PROPERTY。V1 返回成功、输出第一段 7 个标注，两个输入片段中只有一个产生记录，原属性和值未出现在任何输出。P06-EMPTY 要求在每片段的映射与 CLI 明示零标注情况，保留合法空白。P06-HEADER 要求至少在来源对照保留用户属性，或在输出明确给出被排除的字段和值，避免静默丢失采集说明。由作者修正后按同一探针复验。
## P07 渐变迁印

审查者 /root 独立准备 grey.ggr（不透明灰色到蓝色，以 HSV 正向混合），运行 evidence/native_check.py，以 GIMP 3.0.4 的样本逐点对照 Inkscape 1.4 的实际渲染。V1 中 1,000 个像素中心的模型最大误差小于 0.00008/255，重读的 SVG 色标误差 0.794/255，但实际 PNG 在第 974 列误差 5.443/255，超过集成阈值 3。P07-NATIVE 交作者，要求保持阈值并验证修改后实际渲染。运行命令及原样本可以从本目录重放。

## P08 声档台账

审查者 /root 运行独立构造的 bwf_probe.py，损坏一份预期原址 gate.wav，并审查完整 JSON。V1 同时报告该路径读取失败和 REEL-002 确定缺失；这些观测不足以推断身份。P08-DAMAGED 要求对无法验证身份和缺件给出证据一致的分类。另用项目提供的 validate_field_sample.py 检查 2020_FADGI_CUE_SAMPLE_0003.wav，FFmpeg 解包得到 PCM SHA-256 52119d6ccbe2a0e2c81a511ee0fafeed738e7f5e1002d97851b7d359f61b29c1。源样本自身的 originator reference 为空，快照按规则拒绝。

P07-NATIVE 已复验。使用相同 grey.ggr、相同采样点及阈值，实际 Inkscape 最大偏差降为 1.798/255。另传入两种端点颜色，对潮墨样片从 GIMP 到最终 PNG 复测，九项回归通过。[灰蓝对拍](p07-grey-final.json) · [动态端点](p07-tidal-final.json)

P08-DAMAGED 已按相同触发条件复验，报告将原址损坏文件列为 unverified，并指向读取错误及预期位置。[复验输出](bwf-v2.txt)
