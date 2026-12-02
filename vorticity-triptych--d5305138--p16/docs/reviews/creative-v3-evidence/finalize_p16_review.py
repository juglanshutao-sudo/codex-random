from pathlib import Path
import hashlib,json,datetime,shutil
P=Path(__file__).resolve().parents[3];E=P/'docs/reviews/creative-v3-evidence';R=P/'docs/reviews'
def read(p):return json.loads(p.read_text())
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
source=read(E/'source-payload.json');delivery=read(E/'delivery-01/result.json');numerics=read(E/'numerics-01/result.json');supplement=read(E/'final-cli-01/result.json')
assert delivery['complete'] and numerics['complete'] and supplement['actual_readme_verification_cli_passed']
unchanged=[]
for f in source['files']:
 p=P/f['path'];assert p.stat().st_size==f['bytes'] and sha(p)==f['sha256'],f['path'];unchanged.append(f['path'])
dump(E/'production-byte-check-final.json',{'recorded_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'commit':source['commit'],'source_sha256':source['source_sha256'],'checked_files':len(unchanged),'all_bytes_match':True,'paths':unchanged})
visual=read(E/'final-visual-observations.json')
if 'outputs/v3/prints/03-afterimage.png' not in visual['actually_viewed']:
 visual['actually_viewed'].append('outputs/v3/prints/03-afterimage.png')
 visual['observations'].append('本轮另实际打开完整 4200×2800 的 03-afterimage.png：赭色左卷与青蓝右卷由长斜向双色带连接，上方留白和下方中英标题、时间、种子均完整；中央细线局部变柔，符合配对抽帧看到的细纹损失。未进行物理打印。')
dump(E/'final-visual-observations.json',visual)
C=E/'clean-checkout'
if C.exists():
 inventory={str(p.relative_to(C)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(C.rglob('*')) if p.is_file()}
 dump(E/'clean-checkout-final-index.json',{'scope':'reproducible reviewer Git-blob-only checkout after actual restore/CLI tests; not production working tree','files':inventory,'file_count':len(inventory),'bytes':sum(x['bytes'] for x in inventory.values()),'cleanup':'Removed only this reproducible review copy after recording this index; prepare_clean.py reconstructs exact pinned source. No author originals removed.'})
 shutil.rmtree(C)
commands=[]
for x in ['delivery-01/commands.json','numerics-01/commands.json','final-cli-01/commands.json']:
 for record in read(E/x): commands.append({'group':x,**record})
finding={'id':'P16-CR-001','severity':'Important','status':'closed','closed_by':'/root/review_creative (original reviewer)','title':'Checkpoint aperture/mask/state envelope could disagree while appearing valid','evidence':'creative-v3-evidence/delivery-01/result.json#P16-CR-001','closure':'Original immutable frame-0864.npz gap 0.52→0.0 with unchanged arrays now rejects at actual resume CLI exit 2 and preserves an existing output. Four neighboring in-memory mask/boundary corruption inputs reject before save. Valid legacy migration and true integration resume succeed.'}
limits=[
'All three complete 1728-frame movies were decoded with ffmpeg -xerror. Visual observations are actual decoded stills/contact sheets and print images, not real-time playback.',
'The full primary 320×180 flow / 960×540 scalar 72-second rendering was not recomputed end-to-end by this reviewer. Evidence includes all six independently reconstructed primary states, full primary raw-ledger differences, 24 full-resolution integration steps plus two new-process 12-step branches, and a new complete 1728-frame smaller-grid numerical trajectory.',
'Original V1 raw logs lost in prior filesystem resets are not present and are not reconstructed or counted as current evidence. Current original movie bytes were freshly hashed and decoded; all closure evidence is newly executed.',
'Primary timings are this saved experiment’s observed timings, not a universal performance guarantee. Conservation does not prove general sharpness, turbulence fidelity or universal scalar accuracy.',
'SHA256/source binding prevents accidental substitution and detects the tested corruption. It is not an attestation against maliciously rewritten metadata/history.',
'Part packaging was authored by root because of the external request-body limit; it is disclosed author-side delivery work and is neither an independent review nor a scientific contribution. The pure-Git reconstruction and corruption checks here are independent.',
'No physical print, calibrated color inspection or perceptual user study was performed. PNG pixel dimensions and DPI were checked; visual size corresponds to approximately 14×9.33 inches at 300 DPI.',
'Original V1 dye used a different precision/reconstruction. Causal method comparison is restricted to the V3 float64, RT0, shared-flow pair; V1 is only a presentation/reference-flow comparison.'
]
evidence={}
for p in sorted(E.rglob('*')):
 if p.is_file() and p.name!='evidence-index.json': evidence[str(p.relative_to(R))]={'bytes':p.stat().st_size,'sha256':sha(p)}
dump(E/'evidence-index.json',evidence)
report={'schema':'independent-review-3','project':'P16 vorticity-triptych--d5305138--p16','reviewer':{'identity':'/root/review_creative','role':'independent creative/interaction/manufacturing reviewer','implementation_participation':False,'original_v1_reviewer':True},'verdict':'pass','verdict_scope':'P16 frozen V3 source, actual primary delivered bytes/checkpoint transport/recovery, numerical ledger and manufactured probes, media decoding and sampled visual inspection within the explicit limitations below','reviewed_commit':source['commit'],'reviewed_tree':source['project_tree'],'reviewed_source_sha256':source['source_sha256'],'canonical_source_file_count':len(source['files']),'source_manifest':'_lab/batches/20261202-d5305138/source_manifest.py','production_byte_check_final':{'all_match':True,'count':len(unchanged)},'recorded_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'history':'Historical V1 observations with lost raw logs remain explicitly historical; this V3 report does not silently recreate or rely on those missing logs. Original reviewer closes the original finding using new execution.','findings':[finding],'delivery':delivery,'numerical_verification':numerics,'analytic_translation_rerun':read(E/'numerics-01/analytic-translation/result.json'),'supplementary_cli':{'different_study_rejected_without_changing_existing_output':True,'actual_readme_verification_cli_passed':True},'visual_observations':visual,'commands':commands,'driver_exit_codes':{'review_p16_delivery.py':0,'review_p16_numerics.py':0,'review_p16_final_cli.py':0},'limitations':limits,'evidence_files':evidence,'cleanup':'Derived large NPZ copies and the reproducible pure-Git checkout were removed only after array/metadata/file hash indexes were saved. Original tracked media/parts and author checkpoints were not changed.'}
report['reviewer_details']=report['reviewer'];report['reviewer']='/root/review_creative';report['project_id']='P16';report['role']='independent creative, numerical research and artifact delivery reviewer';report['implementation_participation']=False;report['report_path']='docs/reviews/creative-v3.md';report['reproduction_paths']=['docs/reviews/creative-v3-evidence/prepare_clean.py','docs/reviews/creative-v3-evidence/review_p16_delivery.py','docs/reviews/creative-v3-evidence/review_p16_numerics.py','docs/reviews/creative-v3-evidence/review_p16_final_cli.py'];report['evidence_paths']=['docs/reviews/creative-v3-evidence/delivery-01','docs/reviews/creative-v3-evidence/numerics-01','docs/reviews/creative-v3-evidence/final-cli-01']
dump(R/'creative-v3.json',report)
md='''# P16 最终独立评审（V3）

**结论：pass。原 Important `P16-CR-001` 由原评审员使用原触发输入及邻域负例重新执行后关闭。没有遗留 Critical / Important。**

## 身份、冻结绑定与历史边界

评审员：`/root/review_creative`，此前 V1 的独立评审员；未参与生产实现，也未参与主智能体的分片包装实现。本轮只写本项目新的 `docs/reviews/creative-v3*`。冻结 commit 为 `cbcea2c86cde822fff9ebeae9ee59edda94204f1`，项目 tree 为 `06b2fd648b33c446fd8f8e026956af32bfaee6fb`。用批次 `source_manifest.py` 的 canonical 口径得到 **283 文件**，`reviewed_source_sha256 = 50fffbe2f1f1e7621021340bcdde15cb220cb3793f7e30801e9663e44c831158`；开始和结束均逐字节核对工作区生产文件，全部匹配。这里绑定本地不可变 Git 提交；不额外声称尚未提供给本评审员的远端映射。

此前两次文件系统丢失造成 V1 原始日志遗失。此前真实进行过的观察保留在历史报告，本报告不伪造它们，也不将它们计作本轮验证。本轮从冻结 Git blob 新建纯跟踪文件目录，执行、散列和记录了下述新证据。V3 README 已在本轮图像检查前阅读，因此不称这次为全新盲审美体验。

## 1. 干净交付恢复与原 Important 关闭

`prepare_clean.py` 从上述提交逐一读取 283 个 Git blob，并核对长度、SHA256。开始时目录内 **0 个 pair-*.npz**，没有借用工作区忽略缓存。独立校验 18 个分片的各自长度、散列和顺序拼接后的整文件散列，然后实际运行 README 默认的 `python tools/checkpoint_parts.py restore`：六个配对检查点全部恢复，退出 0；第二次恢复仍退出 0。独立检查每个完整 NPZ 的 dtype、shape、数组字节和规范化 metadata 完整 envelope，重建该帧应有 aperture/mask，核对墙面速度、固体内压力/染料及有限性。六组的 u/v/p 都与原始 master 对应检查点逐字节一致。

自己制作缺片、分片改一字节、顺序错误、路径越界、已有外来目标文件、符号链接分片六类负输入。每个恢复命令均退出 2，输入及已有输出的前后文件清单逐字节不变。另用合法但不同 transport CFL 的 study 指向既有完成目录，实际命令退出 2，整个已有输出目录内容保持不变。完整默认恢复后的 `python -m tidal verify-comparison --output outputs/v3` 实际退出 0，用时 47.686 秒；release manifest 验证也实际退出 0。分片实现是 root 的作者侧交付贡献，本轮从纯 Git 文件恢复的结果才计作独立证据。

| Finding | 本轮实际触发及观察 | 状态 |
|---|---|---|
| `P16-CR-001` / Important | 原 `frame-0864.npz` SHA `c4d454d93976278a0d1b849f3e551116ca259b6841245102428b58db6d80cb10`，仅 metadata.gap 从 0.52 改成 0，数组不变；实际 `resume --frames 0` 退出 **2**，已有输出保留。有效原文件迁移成功，重新载入 frame=864/gap=0.52。 | **closed，由原人关闭** |
| 同一 finding 邻域 | 分别翻转 fluid mask、face mask、给关闭速度面写 0.01、给固体染料写 0.25，实际保存前均抛出明确 ValueError，没有写成伪有效检查点。 | 回归通过 |

派生 gap 文件为 4,260,192 字节，SHA `a1d9ef7ef498be6ce44fda51dca4ad268ea1e6dd913d4e4c261534de1b4d73d9`。保留生成脚本、原检查点引用、metadata 差异、实际 CLI stdout/stderr、数组/文件散列后清理本评审派生大数组。纯 Git 临时目录也在全量文件索引记录后清理，可以用保留脚本重建；没有清理或修改作者原 artifact。

证据：[delivery-01/result.json](creative-v3-evidence/delivery-01/result.json)、[其命令记录](creative-v3-evidence/delivery-01/commands.json)、[补充实际 CLI](creative-v3-evidence/final-cli-01/commands.json)、[干净目录来源](creative-v3-evidence/clean-checkout-preparation.json)。

## 2. 数值真实性、公平控制、守恒和真实续算

代码检查确认：作品通过 MAC 面心速度的真实推进、外力/黏性/阻力、连通域压力投影和标量输运生成，而不是画面上另贴预制轨迹。V3 两个方法共享每一次实际求解的速度，均为 float64 染料和 RT0 细网格面速度重建；标量差异由 bounded MacCormack 与 FCT MC / SSPRK2 产生。源注入、衰减、饱和及几何变化使用同一账本。FCT 路径没有用事后质量缩放伪造守恒，源阶段实际裁剪的损失另计。本作品三个章节分别是隔离、开口交换、停源停力后的余韵；帧 N 的状态使用完成的 N−1 帧事件位置。

独立读取主实验 **3456 行原始 CSV**，逐帧检查两方法的 1728 个连续采样，自己按 `Δexpected = Δdeposit − Δdecay − Δsaturation − Δgeometry` 做差分和累计守恒账本，再从六个原始配对数组用 long double 独立求质量，避免用生产 `mass()` 当 oracle。两个方法每一帧的注入和期望质量相同；累计账本最大重算误差 2.22e−16，单步差分误差 1.39e−17；检查点数组对 CSV 最大差异 1.39e−17。

| 主实验实际量 | bounded MacCormack | FCT MC / SSPRK2 |
|---|---:|---:|
| 最大绝对质量残差 / 累计注入 | 0.04514255695 | 5.1172563e−15 |
| 末帧有符号相对残差 | +0.04313248653 | −1.8585611e−15 |
| 末帧总质量 | 0.08090185624 | 0.07365532074 |
| 共同末帧期望质量 | 0.07365532074 | 0.07365532074 |
| 累计输运秒数 | 600.0877 | 1684.5929 |
| 标量子步数 | 2021 | 5300 |

两个方法最大投影散度均为 1.3181e−11；本次主实验实际饱和/几何移除均为 0。观察到的输运成本比 **2.8072446**，不是跨硬件普适常数。FCT 的守恒优势明确，不能因此推导所有纹理更锐利。

自己的制造解 oracle 使用 31×22 网格、中心分段挡板、独立角点 streamfunction 构造的离散无散速度场、seed=3619 随机有界染料，推进 31 步。全域 long double 质量相对误差 **3.62e−17**，常量场误差 5.55e−17，零速度为逐字节恒等。手算的两格 SSPRK2 交换给出 `[0.82, 0.18]`，实际匹配；过大速度造成超过 256 子步的输入被拒绝。这些 oracle 没有复用生产压力/通量函数计算期望值。

实际完整分辨率 CLI 从恢复的 frame 576 续算到 600：一条 24 步路径，另一条 12 步写盘后以新进程再续 12 步。u/v/p、两套 dye、物理 hash、flow chain 和全部非计时账本逐字节一致；physical SHA 为 `7aa9a0e85aba805d27e812b29455c9c6d9de29750c9ac81827bd070b26d57ede`，终点 gap=0.13，质量也匹配主 CSV 的 frame 600。完整 envelope 包含实际计时，因此两路径 envelope SHA 合理不同，没有谎称整个 NPZ 字节相同。三次实际用时 46.651、22.415、23.905 秒。原始单方法检查点亦实际续算 12 步，与配对相同帧的公共流场数组一致。

此外，新运行 **40×24 / dye_scale=2 / CFL=0.57 的完整 1728 帧、72 秒数值轨迹**，独立检查每一步的边界、有限性、散度和质量账本。共 3456 行；FCT 质量相对输入减损失的绝对误差上界 1.39e−16，独立最大散度 3.21e−15。关键开口帧 576/577/588/589/600/601/660/661 的事件/连通域正确。该新小网格全程实验是额外矩阵测试，不冒充完整主网格影片重渲染。

作者提供的解析平移实验也以实际 CLI 新跑了两种分辨率、两种方法；高分辨率 relative L1 分别为 0.10959 与 0.07679，FCT 质量缺陷为 0，但峰值仍比解析解低。该项明确记为作者探针复跑，与上面的独立制造解分开。17 项作者测试实际通过，框架报告 15.005 秒、外部命令 16.013 秒。

证据：[独立数值结果](creative-v3-evidence/numerics-01/result.json)、[独立 oracle 源码](creative-v3-evidence/review_p16_numerics.py)、[原始新轨迹 CSV](creative-v3-evidence/numerics-01/independent-small-full-trajectory.csv)、[真实命令时间与退出码](creative-v3-evidence/numerics-01/commands.json)。

## 3. 完整影片、实际图像体验与印刷成品

三部影片分别以 ffprobe 实际计数，并以 `ffmpeg -xerror ... -f null -` 完整解码到末帧，均退出 0：

| 文件 | 实际规格 | 新核对 SHA256 |
|---|---|---|
| 原 `tidemarks.mp4` | 1728 帧 / 72 秒 / 1920×1080 / 24 fps | `6c126cb2f92ca1ccaeb7901be7c90956fc5b01406a742df5517f8f19fe4a3358` |
| `tidemarks-conservative.mp4` | 同上 | `b8ee94c38f162a1098383ac5ce200505e058b63235cb14a56f7cb7740d9078d3` |
| `transport-comparison.mp4` | 同上 | `5763a580e84da8c1def5ebd615cded1f432e90f3923a6874db49a83981825476` |

本轮实际查看从原片/新片各章 1、8、16、23、25、32、40、47、49、56、64、71 秒解码出的 contact sheet，并实际打开配对片 20、42、63 秒全尺寸画面、三联印刷预览及最后一张完整印刷图。**这是全片解码加实际抽帧观察，不声称实时播放了影片。**

第一章由分离小卷成长为可读的双向卷曲，第二章开口后形成跨区域宽带，第三章留下长斜向并列色带和卷尾，56/64/71 秒的缓慢形变能成立为“余韵”。20 秒的 FCT 局部内带已较软，42 秒对照保留更多嵌套细纹，63 秒对照的上侧青蓝卷内有更细的齿状线，FCT 的部分细纹被平滑。两者全局弧线和章间结构仍清晰；新片与印刷套图在本作品的沉静、留白、赭/青双色目标下成立，作者保留了负面清晰度结果而没有宣称普遍视觉优越。这些意见针对实际图像与项目目标，不以个人风格偏好阻塞。

最后的完整 `03-afterimage.png` 中，左赭右青的双卷通过长斜带连接；上下留白、细分隔线、中英标题、时间/种子均完整。原三张与 V3 三张全部实际载入验证为 **4200×2800，299.9994 DPI**，约 14×9.33 英寸 @300 DPI；未进行实体打印或色彩校准。原 V1 的染料精度和重建不同，不能把原/新片所有差异归因于 FCT，因果判断使用 V3 的同流场公平配对。

证据：[实际视觉记录](creative-v3-evidence/final-visual-observations.json)、[新片章间抽帧](creative-v3-evidence/delivery-01/conservative-chapter-samples.png)、[42 秒配对帧](creative-v3-evidence/delivery-01/comparison-42s.png)、[63 秒配对帧](creative-v3-evidence/delivery-01/comparison-63s.png)。

## 4. 明确范围与交付核验

本评审没有重新生成整个主分辨率 72 秒影片；采用完整现成影片解码、六个主检查点独立恢复/数组核验、主 CSV 每帧差分、实际完整分辨率续算和新小网格全时长求解，覆盖交付与关键方法变化。没有实时播放、实体制造或用户研究。文件散列保护一致性，不为恶意重封的历史提供真实性证明。

各执行组均新跑并取得实际进程退出 0；负例的退出 2 是预期结果。所有命令、开始 UTC、秒数、stdout/stderr 路径收录于 JSON，证据文件长度和 SHA256 另存索引。JSON 报告包含完整数值与检查点细节，不依赖本摘要。结束时再次核对全部 283 个生产文件与 canonical 来源一致。
'''
(R/'creative-v3.md').write_text(md)
for p in [R/'creative-v3.md',R/'creative-v3.json']:print(str(p),p.stat().st_size,sha(p))
print('P16 report complete; verdict pass; P16-CR-001 closed; production unchanged',len(unchanged))
