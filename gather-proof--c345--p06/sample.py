"""An original 19-page field notebook, also usable as a numbered paper dummy."""
import math
from pathlib import Path
import sys

import pymupdf as pdf


NOTES = [
    ('Leave', 'Step outside while the sky is still light. Note the first sound that carries.'),
    ('Threshold', 'A doorway frames the light. Mark the bright side of its edge.'),
    ('Brick', 'Look for the warmest patch of brick. A wall can keep the afternoon.'),
    ('Gravel', 'Slow your pace until you can hear separate stones underfoot.'),
    ('Drain', 'Follow the thin line left by water after the pavement dries.'),
    ('Crossing', 'Wait through a whole change of lights and listen across the street.'),
    ('Glass', 'Find a window that holds a reflection and a room at the same time.'),
    ('Corner', 'Turn a corner and listen for the sound that disappears first.'),
    ('Canopy', 'Trace an opening in the branches. Leave the sky inside it empty.'),
    ('Bench', 'Sit long enough for one unfamiliar sound to become ordinary.'),
    ('Footfall', 'Count the quiet steps between the loud ones.'),
    ('Roofline', 'Sketch five changes of direction in a single roofline.'),
    ('Lantern', 'Notice where the pool of artificial light ends.'),
    ('Air', 'Pause beside a wall, then in the open. Compare the air on your hands.'),
    ('Blue', 'Look up twice, a minute apart. Give each blue its own word.'),
    ('Bridge', 'Stand still and watch the space beneath a bridge for one minute.'),
    ('Return', 'Retrace one block and notice what faced away from you before.'),
    ('Window', 'Choose one lit window and draw only its frame.'),
    ('Home', 'Write down the smallest detail you would otherwise forget.')]


def numbered(count):
    document = pdf.open()
    ink = (.12, .20, .22)
    green = (.14, .38, .39)
    for i in range(count):
        page = document.new_page(width=360, height=510)
        page.draw_rect(page.rect, color=None, fill=(.97, .95, .88))
        page.draw_rect((0, 0, 360, 94), color=None, fill=ink)
        page.insert_text((28, 32), 'WALK NOTES    /    FIELD SERIES', fontsize=10, fontname='hebo', color=(.88, .94, .90))
        title, note = NOTES[i % len(NOTES)]
        page.insert_text((26, 76), title, fontsize=34, fontname='hebo', color=(1, 1, 1))
        page.insert_text((27, 128), 'OBSERVATION', fontsize=9, color=green, fontname='hebo')
        page.insert_textbox((27, 147, 333, 221), note, fontsize=16, lineheight=1.35, color=ink)
        # Contour lines vary by page, giving each proof slot a distinct image.
        for j in range(8):
            points = [(28 + k * 5, 268 + 9 * j + 11 * math.sin(k * .12 + i * .37 + j * .11)
                       + 5 * math.cos(k * .21 + i)) for k in range(61)]
            page.draw_polyline(points, color=green, width=.85)
        page.draw_line((27, 400), (331, 400), color=green, width=.6)
        page.insert_text((28, 431), 'AT DUSK   /   A WALKING NOTEBOOK', fontsize=9, color=ink)
        page.insert_text((27, 479), f'FOLIO {i + 1:02}', fontsize=28, fontname='hebo', color=ink)
        page.draw_polyline([(316, 469), (323, 459), (330, 469)], color=green, width=1.5)
    document.set_metadata({'title': 'Walk Notes: numbered folding proof', 'author': 'Gather Proof workshop'})
    return document


if __name__ == '__main__':
    path = Path(sys.argv[1] if len(sys.argv) > 1 else 'walk-notes.pdf')
    with numbered(19) as document, path.open('xb') as stream:
        stream.write(document.tobytes(garbage=3, deflate=True, no_new_id=True))
