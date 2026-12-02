# 批内工单与验收

本批 20261202-0f263ef70aef 使用 create_batch。/root 是本批主写者，项目负责人只写 candidates.json 分配的项目根目录，输出由 /root 暂存提交。工作树 /workspace/lab-41。范围只含本批，不涉及 Dot。使用临时输出目录和独立端口，不创建嵌套仓库。

各负责人读取自己槽位的数据和本工单。立项记录目标、操作全过程、承诺能力、至少两个难点与不确定性、核验门槛、邻近项目差异、三个实际查阅的参照（精确链接、读取范围、能力比较、剩余差距）、许可与依赖。实用软件留下工作流证据、日期、直接事实与推断。探索项目锁定可反驳假设、实验与拒绝条件，留下数据、原始结果、比较、反例、限制与可复现命令。搜索外部来源可用连接器，shell 出网使用单次 network.enabled 提权。

V0 先用可运行小试验验证最大风险；V1 完成承诺全流程，保存输入、输出、边界测试、演示和源码。尽快向 /root 报告 V1 已冻结，可供独立评审；报告时不要继续变更运行源码直到收到意见。V2 对真实评审发现修正，V3 针对优秀参照的实质差距深化，目标、改动、实测结果、遗留问题逐阶段留痕。独立复验后才可填写通过。CLI/模型无需硬造 UI。GUI 须读下方设计参照，比较四种真正不同方向，实际操作，保存大小屏截图，提供盲审入口。适用时做键盘、小屏、禁用、错误、保存重开、真实成品播放/导出检查。

项目内 README.md 写运行、体验、来源、证据与限制，含 demo 或 evidence 可追踪材料。project.json 至少含 title、project_id、batch_id、category、status、version、summary、core_mechanism、keywords、run、demo、review、作者、证据，demo/review 相对项目路径。维护可独立运行的源码与依赖；不要使用作者机器绝对路径。无需自建网站展示 CLI。所有作者使用 reviews/ 作为独立报告入口，作者可在其他文件中回应问题。

界面参考已核查 https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3 。SKILL.md、references/design-methodology.md、references/craft-patterns.md、references/delivery.md。首屏交互应改变可观察状态；以不同空间组织比较候选；长标签、焦点、触摸区及缩放在运行时核验。小屏检查应覆盖真实操作后的状态。盲审只先给图片与体验目的，由独立评审实际查看。所有源码变动必须绑定可校验版本并做受影响的复验。

浏览器已验证可运行 Chromium 156 + Python Playwright。若默认沙箱因 crashpad 套接字终止，用 exec_command 的 with_additional_permissions + network.enabled:true 运行本地浏览器测试。界面验证尽量用公开可重复的脚本，使用临时浏览器配置目录。示例资源选用许可明确的真实输入或本人创作、注明来源；实用项目至少让一个来自实际工作流的输入进入核心路径，并记录输出。文档互为同一标准解释时，另读对照实现以覆盖至少三个不同优秀成果。研究演示输出适合时以图表或音频配合数值，不把示意当作实测。
