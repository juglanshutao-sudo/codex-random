"""Generate an original, synthetic notebook about water cooling, with three samples per curve."""
import json
from pathlib import Path


def chart(name, temps, color):
    xs = [70, 230, 390]
    symbols = []
    points = []
    for x, temp in zip(xs, temps):
        y = 155 - (temp - 30) * 1.8
        points.append(f'{x},{y:.1f}')
        symbols.append(f'<circle cx="{x}" cy="{y:.1f}" r="5" fill="{color}"/>'
                       f'<text x="{x}" y="{y-12:.1f}" text-anchor="middle">{temp}°</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="460" height="215" viewBox="0 0 460 215">'
            f'<title>{name}: cooling over ten minutes</title><rect width="460" height="215" fill="#f8f7f1"/>'
            f'<g font-family="sans-serif" fill="#23322e"><text x="20" y="25" font-size="18">{name} · °C</text>'
            '<path d="M55 49V166H413" stroke="#8c9892" fill="none"/>'
            f'<polyline points="{" ".join(points)}" stroke="{color}" fill="none" stroke-width="3"/>'
            + ''.join(symbols) + '<g text-anchor="middle" font-size="13"><text x="70" y="190">0 min</text>'
            '<text x="230" y="190">5 min</text><text x="390" y="190">10 min</text></g></g></svg>')


def md(cell_id, source, attachments):
    return dict(id=cell_id, cell_type='markdown', metadata={}, source=source, attachments=attachments)


def make():
    uncovered = {'image/svg+xml': chart('Uncovered', [80, 61, 48], '#93472c')}
    covered = {'image/svg+xml': chart('Covered', [80, 70, 62], '#246a73')}
    return dict(nbformat=4, nbformat_minor=5, metadata={'language_info': {'name':'python'}}, cells=[
        md('open-cup', ['# 同样的热水，十分钟后差几度？\n\n',
            '这是演示导出机制的合成数据。两只杯子的起始水温均为 80 °C，每五分钟读数一次。\n\n',
            '## 敞口杯\n\n![敞口杯从 80 °C 降至 48 °C][curve]\n\n',
            '[curve]: attachment:curve.svg "敞口杯模拟读数"\n'], {'curve.svg': uncovered}),
        md('covered-cup', '## 加盖杯\n\n![加盖杯从 80 °C 降至 62 °C][curve]\n\n'
            '[curve]: attachment:curve.svg "加盖杯模拟读数"\n\n'
            '十分钟后两杯相差 **14 °C**。下面的代码记录这个差值。\n\n'
            '教材中的语法示例应保持可读：`![图](attachment:curve.svg)`。',
            {'curve.svg': covered, 'unused-sketch.svg': uncovered}),
        dict(id='difference', cell_type='code', metadata={}, source='print(62 - 48)', execution_count=1,
             outputs=[dict(output_type='stream', name='stdout', text='14\n')]),
        md('reprint', '## 复习\n\n同一张敞口杯图再次出现。\n\n'
           '<div>\n<img src="attachment:review.svg" width="340" alt="敞口杯曲线">\n</div>\n', {'review.svg':uncovered})])


if __name__ == '__main__':
    (Path(__file__).parent/'cooling.ipynb').write_text(json.dumps(make(), indent=2, ensure_ascii=False)
                                                       + '\n', encoding='utf-8')
