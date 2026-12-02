"""Independent small-instance search. Direct assignment, no graph matching."""
import random
from routes import shortest_walks, minimum_tracks


def solve_by_assignment(jobs, d, greedy=False):
    # A stable first-fit schedule supplies an upper bound.
    def fits(tail, job):
        return tail['end'] + d[tail['to'], job['from']] <= job['start']
    tails = []
    for job in jobs:
        for i, tail in enumerate(tails):
            if fits(tail, job):
                tails[i] = job
                break
        else:
            tails.append(job)
    best = len(tails)
    if greedy:
        return best

    def search(index, tails):
        nonlocal best
        if len(tails) >= best:
            return
        if index == len(jobs):
            best = len(tails)
            return
        j = jobs[index]
        for i, tail in enumerate(tails):
            if fits(tail, j):
                search(index + 1, tails[:i] + [j] + tails[i + 1:])
        search(index + 1, tails + [j])
    search(0, [])
    return best


if __name__ == '__main__':
    rng = random.Random(470)
    places = list('LRC')
    count = 0
    for trial in range(600):
        links = [(a, b, rng.randint(1, 5)) for a in places for b in places
                 if a != b and rng.random() > .23]
        d, _ = shortest_walks(places, links)
        jobs = []
        for _ in range(rng.randint(2, 8)):
            p, t = rng.choice(places), rng.randrange(15)
            jobs.append(dict(start=t, end=t+rng.randint(1, 5), **{'from': p, 'to': p}))
        jobs.sort(key=lambda j: j['start'])
        tracks, witness = minimum_tracks(jobs, d)
        optimum = solve_by_assignment(jobs, d)
        assert len(tracks) == len(witness) == optimum
        assert all(jobs[a]['end'] + d[jobs[a]['to'], jobs[b]['from']] > jobs[b]['start']
                   for i, a in enumerate(witness) for b in witness[i+1:])
        greedy = solve_by_assignment(jobs, d, True)
        if greedy > optimum:
            count += 1
            if count == 1:
                print(f'First greedy counterexample: trial={trial}; routes={links}; calls={jobs}')
                print(f'first-fit={greedy}; optimum={optimum}; chains={tracks}; incompatible={witness}')
    print(f'600/600 exact comparisons and lower bounds matched; first-fit used extra staff in {count}.')
