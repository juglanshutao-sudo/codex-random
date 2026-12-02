"""A witness checker that never invokes the search engine or its successor rule."""


def replay(program, certificate):
    fields = {"format", "program", "outcome", "events", "pc"}
    if not isinstance(certificate, dict) or set(certificate) != fields:
        raise ValueError("invalid witness fields")
    if certificate["format"] != "rendeztrace-witness-1":
        raise ValueError("unsupported witness format")
    if certificate["program"] != program.digest():
        raise ValueError("witness belongs to a different program")
    if certificate["outcome"] not in ("deadlock", "complete"):
        raise ValueError("invalid terminal outcome")
    events = certificate["events"]
    if not isinstance(events, list):
        raise ValueError("events must be an array")
    pc = [0] * len(program.names)
    rows = []
    indices = {name: i for i, name in enumerate(program.names)}
    for step, event in enumerate(events, 1):
        if (not isinstance(event, dict) or set(event) != {"send", "receive", "channel"}
                or any(not isinstance(v, str) for v in event.values())):
            raise ValueError(f"step {step}: invalid event")
        sender, receiver = indices.get(event["send"]), indices.get(event["receive"])
        if sender is None or receiver is None or sender == receiver:
            raise ValueError(f"step {step}: need two distinct declared endpoints")
        for pid, prefix in [(sender, "!"), (receiver, "?")]:
            ops = program.code[pid]
            if pc[pid] == len(ops) or ops[pc[pid]] != prefix + event["channel"]:
                raise ValueError(f"step {step}: {program.names[pid]} is not ready for this event")
        pc[sender] += 1
        pc[receiver] += 1
        rows.append((step, event, tuple(pc)))
    supplied = certificate["pc"]
    if not isinstance(supplied, list) or any(type(x) is not int for x in supplied) or supplied != pc:
        raise ValueError("final program counters disagree with replay")
    pending = [ops[pos] for pos, ops in zip(pc, program.code) if pos < len(ops)]
    sends = {op[1:] for op in pending if op.startswith("!")}
    receives = {op[1:] for op in pending if op.startswith("?")}
    if sends & receives:
        raise ValueError("witness ends while a rendezvous is enabled")
    terminal = "deadlock" if pending else "complete"
    if terminal != certificate["outcome"]:
        raise ValueError(f"witness claims {certificate['outcome']}, actual outcome is {terminal}")
    return rows
