# 诗篇调指谱 V1 独立评审

评审者 /root/arts_review，未参与实现。批次 20261202-39ef7443。单独解出 d2670b5c1fe20d9b022b67e24b030c74c3d64ce3 的项目树，使用 README 所示 CLI。

**结论**　dawn 与 fork 可用于看谱、核对落点、对音练习。两例的可见谱、独立编译结果与 WAV 音高互相吻合。下一轮最有价值的是让领唱者可以检查拿到的整套文件，并保留自己挑选的读法。

1. **缺两份主要排练文件时，verify 仍退出 0。** 我从新导出的 fork 只复制 score.gabc 和 underlay.json 到空目录，普通 verify 仍返回 “Verified selected roles, text, word breaks, pitches and half boundaries.” 帮助与 README 对其 GABC 校验范围有所说明，故这条成功消息在字面范围内成立；但发给领唱者的目录已经无法打开印谱或播放旋律。建议为整个排练包增加验收入口，检出文件缺失、其他版本的 WAV/SVG 混入，并指出具体文件。
2. **并列方案导出后，领唱者要查账本才能核实选择。** 给 fork 使用 `--pick 1,2`，成功输出把三个候选全部列了一遍，没有标示哪行被取用。谱面上的 *still* 确为 ACCENT，第二个文件的约束则会把 *light* 选成终止重音。建议导出时显示每个半节实际采用的序号、词和位置；如增加修订入口，可让选定重音及人工理由在改词后回到可编辑输入。与 Bloomfield Psalm Tone Tool 的可编辑选调、导出场景相比，本作特别有价值的是保存具体编辑决定。单重音/双重音两个自编模板的测试不能代表传统调式全谱。

**纸谱与音轨。** 新导出 dawn、fork，将 SVG 用 Inkscape 栅格化后逐行开图。dawn 的双音在同一个 dawn 上，riv-/er、wa-/ter 的词界可辨，结束双纵线与中止单纵线区别清楚；fork 的第二半节 hold/​still/​light. 为 PREP/ACCENT/TAIL。独立运行 Gregorio 6 的 dump 检查器，两例分别恢复 20/9 个相同音节、音组、词内位置及两处分隔。独立脚本只读 GABC 与 PCM，从波形静音间隔分音节、对持续段做 FFT，对照 c4 谱号约定。21/11 个音符均与谱字匹配，最大误差 0.531 音分；两例最长的内部分隔恰好位于半节交界，均约 0.495 s。真实合唱排练的舒适音区、速度和自然语势仍待领唱者试唱。[fork 实际渲染](arts-fork-v1.png) · [独立波形检查脚本](arts-pcm-v1.py) · [逐音结果](arts-pcm-v1.txt)

**入口及边界。** compare 将 River 换成 Arches 时列出后半节五项变化，第一半节无差异。fork 未给选择时拒绝导出；revised 的角色锁去除了终止式歧义；short 明确还缺一个音节。检查了 underlay.py 的硬约束、editions.py 的音簇导出、pointer.py 的选择和校验路径；复跑六项自带测试全部通过。
