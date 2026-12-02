from pathlib import Path
import sys,os,platform,json,hashlib,datetime
P=Path(__file__).resolve().parents[3];E=P/'docs/reviews/creative-v3-evidence';D=P/'docs/reviews'
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
source=read(E/'source-payload.json');flows=read(E/'flows-01/result.json');oracles=read(E/'oracles-02/result.json');pty=read(E/'manual-pty/raw-pty-index.json')
assert flows['complete'] and oracles['complete'] and pty['all_rendered_frames_fit_80_by_40']
checked=[]
for f in source['files']:
 p=P/f['path'];assert p.stat().st_size==f['bytes'] and sha(p)==f['sha256'],f['path'];checked.append(f['path'])
dump(E/'production-byte-check-final.json',{'commit':source['commit'],'source_sha256':source['source_sha256'],'checked_files':len(checked),'all_match':True,'paths':checked,'recorded_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
dump(E/'environment.json',{'python':sys.version,'executable':sys.executable,'platform':platform.platform(),'os_name':os.name,'terminal':{'actual_pty':True,'columns':80,'rows':40},'reviewer':'/root/review_creative'})
commands=[]
for group in ['flows-01','oracles-02']:
 for record in read(E/group/'commands.json'):commands.append({'group':group,**record})
commands.append({'group':'manual-pty',**read(E/'manual-pty/cooperation-prefix163-command.json')})
for r in pty['real_processes']:
 commands.append({'group':'manual-pty','command':r['script_command_header'],'started_at_utc':r['started_at_utc'],'seconds':r['seconds'],'exit_code':r['exit_code'],'raw':r['raw'],'sha256':r['sha256']})
oldscope=read(D/'creative-v1.json').get('verdict_scope')
finding={'id':'P13-CR-OBS-001','severity':'Minor','status':'closed','closed_by':'/root/review_creative (original reviewer)','title':'Tutorial did not immediately progress its lamp hint after a legal lights-off action','evidence':['docs/reviews/creative-v3-evidence/oracles-02/tutorial-switch-and-cover.json','docs/reviews/creative-v3-evidence/oracles-02/use-lamp0-screen.txt','docs/reviews/creative-v3-evidence/oracles-02/cover-lamp0-screen.txt','docs/reviews/creative-v3-evidence/manual-pty/raw.ans'],'closure':'Actual normal use lamp0 and cover lamp0 routes both immediately show the next door/peek hint; the other lamp stays on; cover alone consumes one cloth. Retoggle and repeat-cover neighbors checked. Real PTY also observed the corrected hint at t13.'}
limits=[
'Final known-map review, not a new blind play. Original V1 blind experience is historical; missing old raw logs have not been recreated. Author routes were explicitly used for full-campaign and cooperative regression, without claiming independent discovery of the winning route.',
'An actual manual walk continuation in the tutorial failed by guard collision at t27; that observed player loss is preserved, followed by an actual successful restart. It is not presented as a winning manual route.',
'Four real POSIX PTY processes were inspected as terminal text. This is not browser/graphical UI or cross-platform validation. The observed runtime was Python '+platform.python_version()+' on '+platform.system()+'.',
'The full campaign is verified for seed13 and the supplied route; independent synthetic 3-guard, acoustic, temporal and ordering tests extend the mechanics evidence, but do not prove every seed, route or difficulty balance.',
'Checksums and deterministic re-execution detect the tested accidental/public-state corruption; they are not an authenticity claim against maliciously rewritten implementations/history.',
'No external player study or fresh independent novice panel was run. Visual/interface judgments refer to the actual terminal experience and the stated terminal-game goal.'
]
oracle_summary={'tutorial_dual_paths':oracles['tutorial-switch-and-cover'],'sound_graph':{'seed':93017,'cases':96,'oracle':'independent Bellman-Ford entered-cell graph with public material losses and closed-door +7'},'evidence_clock':{'fresh_post':[10,1],'aged_post':[12,1],'evidence_tick':10,'fresh_until_exclusive':18,'expiry':28,'report_age_max':12,'no_relay':True,'no_renewal_from_duplicate':True,'stable_tie_source':'A','new_local_sight_supersedes_report':True},'actual_acoustic_report':oracles['actual-local-report-propagation'],'hidden_counterfactual':{'hidden_positions':8,'guard_array_permutations':6,'ticks_per_case':30,'total_ticks':1440,'all_guard_and_report_trajectories_equal':True,'no_guard_sees_player':True,'historical_intel_not_live_tracking':True},'simultaneous_door':oracles['simultaneous-perception-door-opening'],'invalid_commands':oracles['invalid-input-atomicity']}
evidence={}
for p in sorted(E.rglob('*')):
 if p.is_file() and p.name!='evidence-index.json':evidence[str(p.relative_to(D))]={'bytes':p.stat().st_size,'sha256':sha(p)}
dump(E/'evidence-index.json',evidence)
report={'schema':'independent-review-3','project_id':'P13','project_directory':P.name,'reviewer':'/root/review_creative','role':'independent creative, actual terminal interaction, evidence-limited AI and persistence reviewer','implementation_participation':False,'original_v1_reviewer':True,'reviewed_commit':source['commit'],'reviewed_tree':source['project_tree'],'reviewed_source_sha256':source['source_sha256'],'canonical_source_file_count':len(source['files']),'source_manifest':'_lab/batches/20261202-d5305138/source_manifest.py','production_final_all_bytes_match':True,'verdict':'pass','verdict_scope':'P13 frozen rules2 V3 full campaign, local-information cooperation, true saved/in-flight process resume, preserved rules1 replay, actual terminal interaction and stated deterministic scope. This report does not review P14.','history_correction':{'original_untouched_v1_verdict_scope':oldscope,'correction':'The historical P13 creative-v1.json accidentally included the P14 blocker clause. That clause belongs to P14 and is not a P13 finding. Preserve the old file; the current P13 scope and verdict are stated explicitly here. Historical lost raw logs are not counted as current proof.'},'findings':[finding],'commands':commands,'actual_owner_tests':{'count':52,'test_runner_seconds':4.745,'command_wall_seconds':4.853,'exit_code':0},'flow_results':flows,'independent_oracles':oracle_summary,'manual_terminal':{'initial_and_reopened':read(E/'manual-pty/manual-session-observations.json'),'cooperation':read(E/'manual-pty/cooperative-pty-observations.json'),'raw_index':pty},'reviewer_harness_corrections':read(E/'harness-corrections.json'),'driver_exit_codes':{'review_p13_flows.py':0,'review_p13_oracles.py oracles-02':0,'record_p13_pty.py':0,'oracles-01_original_harness':1},'limitations':limits,'report_path':'docs/reviews/creative-v3.md','reproduction_paths':['docs/reviews/creative-v3-evidence/review_p13_flows.py','docs/reviews/creative-v3-evidence/review_p13_oracles.py','docs/reviews/creative-v3-evidence/record_p13_pty.py'],'evidence_paths':['docs/reviews/creative-v3-evidence/flows-01','docs/reviews/creative-v3-evidence/oracles-02','docs/reviews/creative-v3-evidence/manual-pty'],'recorded_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'evidence_files':evidence}
dump(D/'creative-v3.json',report)
md='''# P13 最终独立评审（V3 / rules 2）

**结论：pass。原 Minor `P13-CR-OBS-001` 已由原评审员独立复验两条灯光路径及邻域后关闭。没有发现遗留 Critical / Important。**

## 身份、冻结源与历史范围纠正

评审员：`/root/review_creative`，原 V1 独立评审员；**未参与实现**。本轮只写本项目新的 `docs/reviews/creative-v3*`，不修改生产、旧证据或 Git。绑定不可变 commit `cbcea2c86cde822fff9ebeae9ee59edda94204f1`，项目 tree `a673883384d31fdc5478ca70cf0c22b0278076d6`。依批次 `source_manifest.py` 口径的 141 个 canonical 文件得到 `reviewed_source_sha256 = c469b85b640f855598f52478d40f87124d01c52ed089dd59f6e5ed2f0fd79886`；本轮结束逐文件 SHA/长度核对全部仍一致。不额外声称尚未提供给本评审员的远端映射。

**这是已熟悉旧地图后的最终复验，不是新的盲玩。** 早先确实从用户 README 盲玩过的部分属于历史；旧 raw 日志在文件系统丢失后不可恢复，本报告不重造它们。完整战役及协作回归明确使用作者提供的路线，不能把照路线通关宣传为独立发现最优路径。

旧 `creative-v1.json` 的 `verdict_scope` 混入了 `P14 original blockers remain open.`。这是历史报告的串项文字，并非 P13 的发现。本轮明确纠正其范围为 **P13 游戏**，原文件保留，未无痕覆盖；P14 的独立结论在其自己的报告中。

## 1. 实际终端体验与原 Minor 关闭

本轮用工具创建真实 POSIX PTY，在 **80×40** 终端运行游戏，按键、帮助、信息查看、存档重开都与真实进程交互，`script(1)` 留下完整字节录制。

第一进程从 `(2,8)` 出发，实际按 C 改成 walk，混用 D 和右箭头，再按 W 到 `(6,6)`；C 不耗拍，移动实际按两拍推进。E 于 **t13** 关闭身旁灯后，画面立即更新为“课程 2：灯已熄灭…门 (10,6)…peek e…use annex”。帮助可读，`intel` 没有听闻时明确说“未听到不等于守卫没有交流”，查看这些信息不推进时间。Q 保存退出 0；第二个新进程确实恢复了 t13、位置、walk、灭灯状态和新提示。

我实际继续使用 walk 穿门，t23 看见守卫和威胁格，却继续向东，在 **t27 / `(13,6)` 迎面相撞被捕**。这是保留在新 raw 中的一次真实玩家失败，不伪装成手动获胜。画面解释碰撞原因并提供 restart/next/hub；失败后的动作不推进时间。`:restart` 实际恢复 t0、`(2,8)`、creep、初始灯光与出发物资，随后 Q 退出 0。

| 原 finding | 独立新触发与邻域 | 状态 |
|---|---|---|
| `P13-CR-OBS-001` / Minor：灯已关后教程仍停留在关灯步骤 | 原路线到灯旁，分别真实执行 `use lamp0` 和 `cover lamp0`，两者都立即显示去门/peek 的下一步。只有 cover 消耗一块布；另一盏灯保持亮。use 再开启时提示恢复；重复 cover 被拒且时间/物资/历史不变。真实 PTY 另观察到了 use 分支。 | **closed，由原评审员关闭** |

第三个真实 PTY 从合法的作者辅助前缀 t163 载入第四关：看见 A 在 `(18,6)` 搜索，B 在 `(20,6)` 向东守外围，画面显示 t157 线索已 6 拍、新鲜、余 12 拍。实际 `wait 2` 后，t165 中 B 开始向西移往新外围 `(15,8)`；新的可听喊话标明年龄 8 拍、**仍在原 t175 到期**。`intel` 同时保留 t159 的旧岗位和 t165 的新岗位，文字明确为历史喊话，不假装追踪隐藏守卫。第四个真实 PTY 使用 replay watch，在动作 45→46→45 间按右/左箭头，返回帧的终端内容 SHA 完全一致，Q 退出 0。

独立 Unicode 显示宽度检查确认四个录制中的普通游戏/回放帧均不超过 80 列、40 行；长帮助与 intel 按设计滚动。较长喊话会折行，但本次没有覆盖地图或遮掉关键阶段/期限。界面把“看见的威胁”“听到的旧证据”“推测的风险”分开，适合其终端潜行目标；没有强求本 brief 之外的 GUI。

证据：[四个真实进程索引和退出码](creative-v3-evidence/manual-pty/raw-pty-index.json)、[实际观察记录](creative-v3-evidence/manual-pty/manual-session-observations.json)、[协作真实操作记录](creative-v3-evidence/manual-pty/cooperative-pty-observations.json)、[双灯路径证据](creative-v3-evidence/oracles-02/tutorial-switch-and-cover.json)。

## 2. 完整战役、胜负分支、在途报告的真实保存恢复

以下每条都用实际 CLI 新进程运行，导出后再次以独立进程逐动作 replay 校验，退出 0。完整路径采用作者给定命令，作用是完整回归，范围已明示。

| 场景 | 实际动作数 | 末态 / 拍数 | 核验 |
|---|---:|---|---|
| 独立教程路径 | 35 | won / t91 | 完成第 0 关；初始道具保留 |
| 捕获路径 | 19 | captured / t32 | 没有完成任务 |
| 消耗硬币后撤退 | 3 | retreated / t2 | 硬币 6→5，没有解锁 |
| 完整 rules 2 战役 | **721** | 第 7 关 won / t286 | **8/8 完成，支持 8，16 份档案** |
| 协作后继续等待 | 59 | captured / t177 | 硬币 5，练习关没有假记通关 |
| 协作后的撤离路径 | 70 | retreated / t215 | 硬币 5，未冒充完成第四关 |
| 逾期未撤离 | 7 | failed / t180 | 第五关接应窗口关闭 |

完整战役的八个实际通关拍数依次为 **65、180、154、210、230、228、419、286**，总计 1772；这与单独教程的另一条 91 拍路径分别记录，没有混用。每关后的 completed 增量连续，最终 stock 为 coin 6 / cloth 3 / smoke 2 / wedge 2，没有重复领取奖励的证据。实际体验及内容检查支持关卡确有不同取舍：材质路线、选取档案、共用电路、同伴报告、限时车/机械后备出口、负重/通风道、广播后撤离；不只是增加守卫数的同图重复。没有宣称穷举每条替代路线。

整战役在 **第 360 个动作**后实际保存，保留不可变中点文件，再由新进程完成剩余部分；全部 actions（含 public map）与最终 digest 精确相同。最终战役 digest 为 `aacfaf02e53e1e939d37ed72f50d0b435d32e2f7aad65a68063124eaf6b1789f`。

规则 2 的关键恢复另外做两次：**t157** 保存时真实存在 deliver=159、evidence_tick=157、收件人 B 的在途报告；**t159** 保存时 B 已采用同一线索执行外围任务。两份保存都在续玩前单独冻结，之后各以新进程完成撤退并再次 replay，所有 action/public/digest 与未中断版本完全相同。不是仅把一个已完成状态反序列化后声称恢复了在途机制。

旧 rules 1 原文件也实际使用当前入口 `python -m shutterwatch replay evidence/campaign-replay.json` 自动路由：**723 动作**、规则 1、旧 digest `1457900843b1e2de43e6641c360552e241bf5499891a039894b759bb20b0ecc0`，退出 0，源文件字节未变。旧 723 动作不替代本轮 rules 2 的 721 动作。另由保留旧引擎创建真实旧存档，当前 App 尝试 load 后明确拒绝，现会话对象/digest 与旧文件均不变，并提供正确旧入口说明。

一个自己修改 public map 后重新封正确 checksum 的回放仍被实际 CLI 拒绝，退出 2；说明验证不止比较外层散列。11 个自造错误命令也逐个验证不改变时间、状态或历史。52 项作者测试新跑通过，测试框架 4.745 秒，命令墙钟 4.853 秒。

证据：[完整场景结果](creative-v3-evidence/flows-01/result.json)、[全部命令/时间/退出码](creative-v3-evidence/flows-01/commands.json)、[t157 不可变在途存档](creative-v3-evidence/flows-01/coop-157-frozen.json)、[t159 不可变采用后存档](creative-v3-evidence/flows-01/coop-159-frozen.json)、[重封谎报的拒绝日志](creative-v3-evidence/flows-01/resealed-public-map-replay-rejected.stderr.txt)。

## 3. 新机制的独立 oracle 和负输入

这些是评审员自己构造的输入/预期，不是只重新运行作者 tests，也不作为合法玩家通关路线宣传。生产源码未改。

**声场。** 用 seed=93017 自造 96 个 10×9 的混合材质/墙/门地图，将四邻接移动写成“进入格子的损失”有向图，以独立 Bellman–Ford 松弛求最短能量损失；常量来自公开规则，不导入生产 MATERIALS 或 Dijkstra。包含 0 强度、不同源点、开/关门和绕行，全场正能量结果与生产逐格完全一致。

**证据年龄及外围岗位。** 手解一条单走廊：anchor `(7,1)`、报告人原位置 `(3,1)`，新鲜半径的预期岗位 `(10,1)`，过 8 拍后的岗位 `(12,1)`。实际逐拍一致。证据 t10 的声音即使被重复传来、伪设更晚 expires，也保持 t28 到期；t28 后不再打开旧案，不发生转报放大。报告年龄 12 可接受、13 拒绝，未来报告拒绝。相同质量 A/Z 报告换序仍选 A；新直接目击替换旧外围案，形成自己的 t15 目击及 t39 截止。

**合法本地传播。** 另一实际 Session 合成地图让玩家和两个守卫被完整墙隔开，没有替换视觉或声学函数。A 听见局部声音，B 不能直接听见这次低强度声源；A 的喊声 24 经开门抵达 B 的手算能量为 4，关门再减 7 则不可达。实际只有开门场景把 B 放入报告收件人，t1 形成报告，t2 B 仍巡逻，t3 才成为 perimeter；B 不继续发出转报。封闭另一室的玩家没有获得这些喊话。

**隐藏玩家不干扰与数组顺序。** 在固定两室地图、同一真实局部声源和三名守卫下，置换 **8 个不可见玩家位置 × 6 种守卫数组排列 × 30 拍，共 1440 拍**。每一拍真实 guard_sees 都为 false；按 guard ID 归一后的完整 guard 状态及在途 reports 逐拍一致，且场景确实经过外围协作。直接改变隐藏守卫的当前 role/post 不会改写玩家 intel；历史记录在自己的到期时间正确显示过期。

**同拍感知。** 自造狭窄门道，让 A 在 tick 1 打开挡在 B 与亮处玩家之间的门。期望是所有观察先取样，故 B 在 tick 1 仍未看见，tick 2 才形成直接目击。AB/BA 两种输入数组次序都得到这一结果。它区别于“仅排序 guard 更新但仍让后一名读到本拍新门状态”的伪同步实现。

证据：[独立输入与实现](creative-v3-evidence/review_p13_oracles.py)、[96 个声图及期望数组](creative-v3-evidence/oracles-02/independent-sound-graph.json)、[年龄与岗位完整轨迹](creative-v3-evidence/oracles-02/independent-evidence-age-and-post.json)、[隐藏位置/排列反事实](creative-v3-evidence/oracles-02/hidden-player-and-array-order-counterfactual.json)、[同拍开门](creative-v3-evidence/oracles-02/simultaneous-perception-door-opening.json)。

## 4. 明确失败、限制与最终绑定

初次 reviewer oracle harness 错把 lamp0 的公共隐式编号当作内部字典 `id` 字段，抛出 KeyError、退出 1。这是评审脚本错误，未触发生产错误。失败脚本和 raw 完整保留于 attempt01/oracles-01；改为用公开已知 `(7,6)` 位置选灯后，在独立 oracles-02 全组新跑通过。没有删除该失败记录或把失败说成成功。

本次实际环境是 Linux/POSIX PTY、Python 3.12.13（具体构建见环境 JSON）；未声称 Windows、浏览器、所有 seed 或所有可能动作路径通过。主战役为 seed 13 的完整路径，独立地图矩阵补充了机制边界，但不构成统计难度或新手可用性研究。没有重复宣称初审盲玩，也没有以作者路线替代原 reviewer 的关键负输入。

所有 raw、输入、脚本、命令开始 UTC、耗时、退出码与文件 SHA/长度均在 JSON 或证据索引中。四个真实 PTY 进程均退出 0；预期负例明确保留退出 2。最终 141 个生产文件再次逐字节匹配冻结 canonical source。对本报告声明的范围，P13 可通过最终独立验收。
'''
# Use the actually observed interpreter version; do not freeze a guessed patch release.
md=md.replace('Python 3.12.13', 'Python '+platform.python_version())
(D/'creative-v3.md').write_text(md)
for p in [D/'creative-v3.md',D/'creative-v3.json']:print(p.stat().st_size,sha(p),str(p))
print('P13 report complete; pass; P13-CR-OBS-001 closed; unchanged production',len(checked))
