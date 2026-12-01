"""Construct two timestamp-identical histories and an infeasible offset jump."""
import json
from clock_model import InconsistentTrace, delays, estimate, exchange


def cases():
    stamps = [(100, 103, 108, 112), (200, 201, 207, 216)]
    result = estimate(stamps)
    worlds = []
    for offset in (result.lower, result.upper):
        paths = [delays(row, offset) for row in stamps]
        replay = [exchange(row[0], offset, *path, row[2] - row[1])
                  for row, path in zip(stamps, paths)]
        worlds.append(dict(offset_us=offset, one_way_us=paths, replay=replay))
    jump = [exchange(i*1000000, 20000 * (i >= 4), 2000, 2000, 137) for i in range(8)]
    try:
        estimate(jump)
    except InconsistentTrace as exc:
        reason = str(exc)
    else:
        raise AssertionError("jump was accepted")
    return dict(observed=stamps, possible_worlds=worlds, jump_stamps=jump, jump_result=reason)


if __name__ == "__main__":
    print(json.dumps(cases(), indent=2))
