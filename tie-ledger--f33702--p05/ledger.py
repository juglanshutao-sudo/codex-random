"""Read note-level sound and engraving tie evidence from partwise MusicXML."""


def audit(root):
    chains = []
    for part in root.findall('part'):
        for channel, path in [('sound', 'tie'), ('print', 'notations/tied')]:
            active = {}
            for bar, measure in enumerate(part.findall('measure'), 1):
                for ordinal, note in enumerate(measure.findall('note'), 1):
                    ref = f"{part.get('id')}/m{bar}/n{ordinal}"
                    pitch = tuple(note.findtext('pitch/' + field) for field in ('step', 'alter', 'octave'))
                    for mark in note.findall(path):
                        if mark.get('type') == 'start':
                            chain = dict(channel=channel, notes=[ref], status='open')
                            active[pitch] = chain
                            chains.append(chain)
                        elif mark.get('type') == 'stop' and pitch in active:
                            chain = active.pop(pitch)
                            chain['notes'].append(ref)
                            chain['status'] = 'closed'
    return dict(chains=chains, findings=[])
