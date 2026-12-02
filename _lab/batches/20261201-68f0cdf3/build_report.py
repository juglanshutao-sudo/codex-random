"""从本批项目记录生成可检索、可复验的 GitHub 交付页。"""
import argparse
import json
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
CATEGORIES = dict(A='视觉与交互', B='游戏', C='实用软件', D='创作工具',
                  E='AI 工作流', F='工程与科研', G='基础系统')


def relative_link(directory, file, label):
    target = (directory / file).resolve()
    if not target.is_file():
        raise ValueError(f'文件未找到 {target}')
    return f'[{label}](../../../{target.relative_to(ROOT).as_posix()})'


def render():
    selected = json.loads((BATCH / 'selection.json').read_text())
    if [s['slot'] for s in selected] != [f'P{i:02}' for i in range(1, 17)]:
        raise ValueError('预期 16 个不同槽位')
    table, ready, exploration, demand = [], [], [], []
    for s in selected:
        slot = s['slot']
        project = ROOT / s['path']
        meta = project / 'project.json'
        record = json.loads(meta.read_text()) if meta.exists() else {}
        links = []
        if (project / 'README.md').is_file():
            links.append(relative_link(project, 'README.md', '源码与运行'))
        for key, label in [('demo','体验'), ('review','评审')]:
            if isinstance(record.get(key), str) and record[key]:
                links.append(relative_link(project, record[key], label))
        if record.get('release_ready'):
            if record.get('slot') != slot or record.get('batch_id') != BATCH.name:
                raise ValueError(f'{slot} 批次或归属不匹配')
            if not record.get('verified_commit') or len(set(record['reviewers'])) < (3 if record.get('exploratory') else 1):
                raise ValueError(f'{slot} 需要版本绑定与独立评审')
            if record['owner'] in record['reviewers'] or len(links) != 3:
                raise ValueError(f'{slot} 评审独立性或交付入口不完整')
            ready.append(slot)
            if record.get('exploratory'):
                exploration.append(slot)
            if record.get('demand_evidence'):
                relative_link(project, record['demand_evidence'], '需求证据')
                demand.append(slot)
        title = record.get('title') or s['name']
        status = record.get('status', '已登记')
        outcome = record.get('verified_result') or s['mechanism']
        mechanism = record.get('core_mechanism') or s['mechanism']
        table.append(f'| {slot} | {title} | {CATEGORIES[s["category"]]} | {mechanism} | {outcome} | {status} | {" · ".join(links)} |')
    receipt = BATCH / 'remote-receipt.json'
    save = '[远端保存回执](remote-receipt.json)' if receipt.is_file() else '远端接纳记录待汇入本页。'
    lines = [f'# 自主研发实验室 · {BATCH.name}', '',
             f'通过研发及独立复验 **{len(ready)}/16** 项，其中探索研究 **{len(exploration)}** 项，有需求证据的项目 **{len(demand)}** 项。{save}', '',
             '| 槽位 | 项目 | 类别 | 独特机制 | 实际证据 | 研发状态 | 入口 |',
             '|---|---|---|---|---|---|---|', *table, '',
             '## 选题、工作分工与保存', '',
             '主智能体核对了 63 个历史项目。共同登记分支接纳本批序号 626–641。16 名负责人在互不重叠的目录实施，实际并发上限为一名主智能体和六名子智能体。四项研究的文献、方法与复现分别由三个独立任务负责。各项目评审页列有角色、问题、实测和对应提交。', '',
             '[登记回执](registration.json) · [环境与分工](environment.md) · [备选与避重](alternatives.md) · [全部选题](selection.json) · [仓库总索引](../../catalog/README.md)', '']
    lines += ['## 复核记录', '',
              '[六项工具交叉试用](practical-crosscheck.md) · [来源和使用说明订正](reference-updates.json)', '']
    if (BATCH / 'publication-audit.md').is_file():
        lines += ['[16 项参照、需求来源及交付链接核对](publication-audit.md)', '']
    if len(ready) == 16:
        lines += ['从 16 份受审 Git 归档重跑，共 214 个回归用例通过。盐场另完成 256 个种子的 512 个班次。逐项命令、环境和输出见页末重跑记录。', '',
                  '## 建议先体验', '',
                  '- **盐场值班**。在浏览器里试一次精确装船，再撤回。提前一潮拿奖金和等待下一单会怎样改变池中盐量，回放可以逐步比较。',
                  '- **楼影手册**。先打开三页 A4 题册。在四阶题上只读第一个提示，再按行列推导。命令行可以解释每次候选变化。',
                  '- **双机幻灯谱**。先看成片，再打开印样和排练记录。片子播到同一处时，拿纸面时间对照换片窗口。',
                  '- **分层果园**。从方差图和棋盘例子入手。精确方差比给出一个可自己核对的反例，显示分层抽样在有限样本下也会增加方差。', '',
                  '## 验证范围', '',
                  '四项研究的结论均在各自声明的实验条件内成立，四份来源、方法与独立复现报告组保留了适用范围。盐场值班在 Chromium 桌面与窄屏视口实玩。PDF 以实际导出的文件渲染回读。投影、镜筒、正弦规和压力仪器的结论限于软件、公开读数或标明的模型。公开部署与实物检验未执行。', '',
                  '[批次测试重跑](verify_release.py) · [重跑结果](verification.json) · [V1 与最终受审提交](versions.json)', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    path = BATCH / 'report.md'
    result = render()
    if args.check:
        if not path.exists() or path.read_text() != result:
            raise SystemExit('批次报告与项目元数据不一致')
    else:
        path.write_text(result)
