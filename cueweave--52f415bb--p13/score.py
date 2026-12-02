"""Validate and normalize a Cueweave score and request performance."""
from fractions import Fraction as F

VOICES = ('bell', 'reed', 'bass', 'knock')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def beat(value, where):
    require(type(value) in (int, str), f'{where}: use an integer or quoted fraction')
    try:
        result = F(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError(f'{where}: invalid beat {value!r}') from exc
    require(result.denominator <= 960 and abs(result) <= 100000, f'{where}: beat outside supported grid')
    return result


def obj(data, fields, where):
    require(isinstance(data, dict), f'{where}: expected an object')
    require(set(data) == set(fields), f'{where}: expected fields {", ".join(fields)}')


def validate(score, trace):
    obj(score, ['title','bpm','start','sections','routes'], 'score')
    obj(trace, ['end','requests'], 'trace')
    require(isinstance(score['title'], str) and score['title'].strip(), 'title: expected text')
    bpm = score['bpm']
    require(type(bpm) is int and 30 <= bpm <= 300, 'bpm: expected integer 30..300')
    sections = {}
    require(isinstance(score['sections'], dict) and 1 <= len(score['sections']) <= 128, 'sections: expected 1..128 sections')
    for key, source in score['sections'].items():
        require(isinstance(key, str) and key.strip(), 'section requires a name')
        obj(source, ['length','pickup','notes'], key)
        length = beat(source['length'], key+'.length')
        pickup = beat(source['pickup'], key+'.pickup')
        require(length >= F(1,16) and pickup >= 0, f'{key}: require loop >= 1/16 beat and pickup >= 0')
        require(isinstance(source['notes'], list), f'{key}.notes: expected list')
        notes = []
        for i, note in enumerate(source['notes'], 1):
            where = f'{key}.notes[{i}]'
            require(isinstance(note, list) and len(note) == 5, f'{where}: expected [at, length, pitch, voice, level]')
            at, duration = beat(note[0], where), beat(note[1], where)
            pitch, voice, level = note[2:]
            limit = 0 if at < 0 else length
            require(-pickup <= at < limit and duration > 0 and at+duration <= limit, f'{where}: note crosses its section boundary')
            require(type(pitch) is int and 24 <= pitch <= 96, f'{where}: pitch must be MIDI 24..96')
            require(voice in VOICES and type(level) is int and 1 <= level <= 100, f'{where}: invalid voice or level')
            notes.append((i,at,duration,pitch,voice,level))
        sections[key] = {'length':length, 'pickup':pickup,'notes':notes}
    require(isinstance(score['start'], str) and score['start'] in sections, 'start: unknown section')
    routes = {}
    require(isinstance(score['routes'],dict), 'routes: expected source/target mapping')
    for src, dests in score['routes'].items():
        require(src in sections and isinstance(dests,dict), f'routes.{src}: unknown source or target mapping missing')
        for dst, values in dests.items():
            require(dst in sections and dst != src, f'routes.{src}.{dst}: invalid target')
            require(isinstance(values,list) and values, f'routes.{src}.{dst}: expected at least one gate')
            gates = [beat(v, f'routes.{src}.{dst}') for v in values]
            require(len(set(gates)) == len(gates) and all(0 <= g < sections[src]['length'] for g in gates),
                    f'routes.{src}.{dst}: duplicate or out-of-loop gate')
            routes[src,dst] = sorted(gates)
    end = beat(trace['end'],'trace.end')
    require(0 < end*60/bpm <= 180, 'trace.end: render must last more than 0 and at most 180 seconds')
    require(isinstance(trace['requests'], list), 'trace.requests: expected list')
    requests = []
    for i, row in enumerate(trace['requests'],1):
        require(isinstance(row, list) and len(row)==2, f'request {i}: expected [beat,target]')
        at = beat(row[0], f'request {i}')
        require(0 <= at < end and (not requests or at >= requests[-1][0]), f'request {i}: outside trace or time out of order')
        require(isinstance(row[1],str) and row[1] in sections, f'request {i}: unknown target {row[1]!r}')
        requests.append((at,i,row[1]))
    return sections, routes, requests, end
