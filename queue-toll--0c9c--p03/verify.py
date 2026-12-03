from model import POLICIES, Ticket, generate, simulate


def main():
    for policy in POLICIES:
        visits, _ = simulate([Ticket(0, 1), Ticket(10, 3)], policy, 99)
        assert [v.start for v in visits] == [0, 10]
        assert not any(v.moves for v in visits)
    checked = 0
    for scene in ('fixed','mixed'):
        for seed in range(4):
            tickets = generate(scene, seed, 80)
            for walk in (0,2,6):
                for policy in POLICIES:
                    visits, trace = simulate(tickets, policy, walk, log=True)
                    for i, (v, t) in enumerate(zip(visits, tickets)):
                        assert v.start >= t.arrival and v.finish == v.start + t.service
                        starts = [e for e in trace if e[1:3] == ('start', i)]
                        assert len(starts) == 1
                        depart = [e[0] for e in trace if e[1:3] == ('walk', i)]
                        back = [e[0] for e in trace if e[1:3] == ('return', i)]
                        assert [d+walk for d in depart] == back
                        assert v.moves == len(depart)
                    for server in (0,1):
                        used = sorted((v.start,v.finish) for v in visits if v.server == server)
                        assert all(a[1]<=b[0] for a,b in zip(used,used[1:]))
                    if policy == 'guarded':
                        assert all(v.moves<=1 for v in visits)
                    checked += 1
    print(f"{checked} traces passed: conservation, service exclusion, walk time, transfer cap.")


if __name__ == '__main__':
    main()
