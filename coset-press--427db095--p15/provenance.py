"""Explain a verified merge by identifying the archived definition behind each arrow."""


class History:
    def __init__(self):
        self.birth = {}
        self.parent = {}
        self.definitions = []

    def path_to_live_class(self, row):
        steps = []
        while row in self.parent:
            row, step = self.parent[row]
            steps.append(step)
        return row, steps

    def arrows(self, source, letter):
        """Prefer the witness requiring least identification history, then earliest definition."""
        choices = {}
        for number, a, x, b in self.definitions:
            if x == letter:
                left, right, direction = a, b, "forward"
            elif x.swapcase() == letter:
                left, right, direction = b, a, "inverse"
            else:
                continue
            i, left_proof = self.path_to_live_class(left)
            if i != source:
                continue
            j, right_proof = self.path_to_live_class(right)
            score = (len(left_proof) + len(right_proof), number)
            if j not in choices or score < choices[j][0]:
                edge = dict(source_class=i, letter=letter, target_class=j, raw_source=left, raw_target=right,
                            direction=direction, definition_step=number, source_merges=left_proof,
                            target_merges=right_proof)
                choices[j] = score, edge
        return {row: edge for row, (_, edge) in choices.items()}

    def record(self, archive, step):
        event = archive["trace"][step-1]
        if event["op"] == "define":
            source, letter, new = event["source"], event["letter"], event["new"]
            self.definitions.append((step, source, letter, new))
            self.birth[new] = step
            return dict(step=step, op="define", source=source, letter=letter, new=new,
                        depends_on=[self.birth[source]] if source != 1 else [])
        keep, drop = event["keep"], event["drop"]
        why = event["reason"]
        kind = why["kind"]
        if kind == "column":
            start, start_steps = self.path_to_live_class(why["source"])
            choices = self.arrows(start, why["letter"])
            edges = [choices[keep], choices[drop]]
            basis = dict(kind=kind, raw_start=why["source"], start_class=start, letter=why["letter"],
                         source_merges=start_steps)
        else:
            word = archive["presentation"][kind][why["number"]]
            row, start_steps = self.path_to_live_class(why["start"])
            basis = dict(kind=kind, equation_number=why["number"]+1, word=word, raw_start=why["start"], start_class=row,
                         source_merges=start_steps)
            edges = []
            for ch in "" if word == "1" else word:
                options = self.arrows(row, ch)
                if len(options) != 1:
                    raise ValueError(f"step {step}: relation witness is not unique in this prefix")
                row, edge = next(iter(options.items()))
                edges.append(edge)
        dependencies = set(start_steps)
        for edge in edges:
            dependencies.add(edge["definition_step"])
            dependencies.update(edge["source_merges"])
            dependencies.update(edge["target_merges"])
        self.parent[drop] = keep, step
        return dict(step=step, op="merge", keep=keep, drop=drop, basis=basis,
                    arrows=edges, depends_on=sorted(dependencies))


def explain(archive, step, ancestry=False):
    """The caller validates the complete archive before displaying a proof excerpt."""
    if type(step) is not int or not 1 <= step <= len(archive["trace"]):
        raise ValueError("explain requires an event number from 1 to the trace length")
    history = History()
    records = {i: history.record(archive, i) for i in range(1, step+1)}
    if not ancestry:
        return records[step]
    needed, pending = set(), [step]
    while pending:
        current = pending.pop()
        if current not in needed:
            needed.add(current)
            pending.extend(records[current]["depends_on"])
    return dict(step=step, events=[records[i] for i in sorted(needed)])
