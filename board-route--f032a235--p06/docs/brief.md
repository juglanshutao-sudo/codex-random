# 立项与取舍

供已有沟通板的家庭、教师或本人使用。设备充电、维修或外出时，照熟悉的格位指词。家人可查词学会从首页怎么翻。页码按可达顺序生成，重新导入改版板组后，应整本重印。没有当事人试用证据。

- OpenAAC 的 Ruby 转换器能把 OBZ 转 PDF/PNG，依赖 ImageMagick 与 Node。本作以单文件可离线打开的 HTML 做中间成品，同时给出可核查的按键索引。[OBF Parser](https://github.com/open-aac/obf)
- AAC Board Viewer 的 React 组件有实时点击、风格保留和扫描/直触指标。本作保留格位与板间跳转并将目标页印在键上，最短路径只计点键次数。[AAC Board Viewer](https://github.com/willwade/aac-board-viewer)
- shayc 的 TypeScript 库用 Zod 处理 OBF/OBZ、媒体和扩展。本作只解释影响纸本的字段，未知按钮动作留诊断；不回写源包。[Open Board Format](https://github.com/shayc/open-board-format)

最高风险是把 manifest.root 当 ID 或按 buttons 数组压紧排版。限第一次小实验为一份上游包与一份五板合成包。成功条件是三张上游板的 12 个格位保持不动；合成包只印四张，回链、两条等长路径和坏链能分别定位。若失败，先限定 OBF、修好格位再恢复 OBZ。上游回归包由 CoughDrop 开发，MIT，未改动，无外部图像。详见 examples/upstream/LICENSE。[原始文件](https://github.com/open-aac/obf/blob/9a143b485904293c995fcc8c28d7bbf6a018c2b5/spec/samples/links.obz)

## 四种界面

1. 桌上沟通册。当前板在浅米底纸页中心，以深绿翻页标记和大号词卡区分说词、翻页。保留原网格；搜索与打印摆在页眉。选择此项，因屏幕与纸本的找词位置一致。
2. 字典。逐词列出坐标和路径，查询快，但词条先行会掩盖熟悉的位置。
3. 关系图。以节点和连线选择板，循环容易发现；在窄屏线条拥挤。
4. 单键步进。一次呈现一个候选，适合依次扫描；纸本与屏幕的位置记忆很难对应。

手机保持格序；过宽板组允许横向滚动。按 Tab 到搜索、当前板的跳转键与打印按钮；用回车选择搜索结果。空结果当场反馈，媒体不可用时留标签。静态显示，不使用动效。使用系统 sans-serif 和 Noto Sans CJK SC 回退。规格解读、验证、比较与开源资源下载已实际执行。工具选用 Python 标准库完成导入和生成，Chromium/Playwright、PyMuPDF 做端到端验收，Pillow 绘制自作教学符号，仅用于复现夹具。
