"""Check delivery against the application's local histories, not the vector gate."""


def audit(net):
    failures = []
    parents = {}
    for origin, node in net.nodes.items():
        before = set()
        counts = [0] * len(net.names)
        for mid in node.log:
            msg = net.messages.get(mid)
            if msg is None:
                failures.append(f"{origin}: unknown delivered message {mid}")
                continue
            idx = net.index[msg.sender]
            counts[idx] += 1
            if mid in before:
                failures.append(f"{origin}: duplicate delivery {mid}")
            if msg.sender == origin:
                parents[mid] = before.copy()
                if tuple(counts) != msg.stamp or msg.serial != counts[idx]:
                    failures.append(f"{mid}: stamp disagrees with publisher history")
            before.add(mid)
        if counts != node.clock:
            failures.append(f"{origin}: clock disagrees with delivered counts")
    for mid in net.messages:
        if mid not in parents:
            failures.append(f"{mid}: publisher did not locally deliver broadcast")
    for name, node in net.nodes.items():
        seen = set()
        for mid in node.log:
            missing = parents.get(mid, set()) - seen
            if missing:
                failures.append(f"{name}: {mid} preceded dependencies {sorted(missing)}")
            seen.add(mid)
        for mid in node.held:
            if mid in seen or mid not in parents or parents[mid] <= seen:
                failures.append(f"{name}: inconsistent buffer entry {mid}")
    return {"ok": not failures, "broadcasts": len(net.messages),
            "deliveries": sum(len(n.log) for n in net.nodes.values()),
            "buffered": sum(len(n.held) for n in net.nodes.values()),
            "violations": failures}
