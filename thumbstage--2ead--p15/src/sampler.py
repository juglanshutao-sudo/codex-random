"""One real-scale, monochrome proof made of a leader, two frames per track and a guide."""
from binding import face, point_string

MOTIFS={
 'water': ['M7 2Q4 8 4 11a3 2.6 0 0 0 6 0Q10 8 7 2Z','M1 12q5 0 9 -5q3 -4 7 -3q-4 2 -2 4q1 2 4 1q-4 5 -8 3q-4 -1 -10 2Z'],
 'queue': ['M0 7q4 1 8 0q3 -1 3 -4q0 -3 3 -2l3 1l-3 1q0 5 -3 7q-4 3 -8 0Z M7 11v4h-2 M10 11l2 4h2',
           'M4 7q4 1 8 0q3 -1 3 -4q0 -3 3 -2l3 1l-3 1q0 5 -3 7q-4 3 -8 0Z M11 11l-2 4h-2 M14 11l1 3h2'],
 'moon': ['M12 1a6 6 0 1 1 -.01 0Z M0 16h24','M13 11a4 3 0 1 1 -.01 0Z M0 16h24']
}
NAMES={'leader':'前导叶','water':'水脊','queue':'队列','moon':'月光'}


def face_drawing(n,label):
    track,frame=face(n)
    bits=[label(9,9,'原大试片  /  左侧装订',2.8),
          label(9,32,f'{n:02}',16),label(10,45,'前导叶' if not n else f'{NAMES[track]}  ·  第 {frame} 幕',4)]
    if n:
        motif=MOTIFS[track][frame-1]
        bits.append(f'<path transform="translate(47 20) scale(1.2)" d="{motif}" fill="none" stroke="#353535" stroke-width=".65" stroke-linejoin="round" stroke-linecap="round"/>')
    bits += [label(9,56.5,f'LEAF {n:02} | {track.upper()} {frame}',2.7),label(81.8,56.5,'正面 ↑',2.5,'text-anchor="end"')]
    return ''.join(bits)

def sampler(label):
    def leaf(n):
        x,y=8+99*(n%2),18+65*(n//2)
        key=n if n<6 else 24
        return (f'<g transform="translate({x} {y})"><polygon class="die" points="{point_string(key)}"/>'
                '<path class="bind" d="M5 1v58"/>'+face_drawing(n,label)+'</g>')
    sheet=['<svg class="sheet sample" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 297" width="210mm" height="297mm" aria-label="一张 A4 七叶装订试片">',
           label(8,10,'第三个拇指印  /  七叶试片',4),label(202,10,'A4  ·  单面  ·  原大 100%',3.1,'text-anchor="end"')]
    sheet.extend(leaf(i) for i in range(7))
    for y,text,size in [
       (220,'装订与排错',4.7),(228,'沿外实线剪；保留凸台，虚线是书脊。',3.1),
       (235,'00 在上，06 在底；正面朝上夹紧左边。',3.1),
       (242,'右手固定高度，向左翻，末叶不留凸台。',3.1),
       (250,'上档  11 mm   →   看 01、04',3.35),
       (257,'中档  30 mm   →   看 02、05',3.35),
       (264,'下档  49 mm   →   看 03、06',3.35),
       (272,'上档先露 02？检查 01、02 是否倒序。',3.1)
    ]: sheet.append(label(107,y,text,size))
    sheet.append('<path d="M8 282v4 M8 284h50 M58 282v4" fill="none" stroke="#222222" stroke-width=".3"/>')
    sheet.extend([label(62,285,'50 mm',2.8),label(202,285,'先量线长，再裁试片',2.8,'text-anchor="end"'),'</svg>'])
    return ''.join(sheet)
