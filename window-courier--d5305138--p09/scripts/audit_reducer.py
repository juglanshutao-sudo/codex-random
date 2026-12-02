"""Small exhaustive reference oracle. NO imports from window_courier.

An intentionally simple sorted-list event model independently computes wire
decisions and recovered bytes; each subset is also run in a real CLI process.
This author-written oracle is testing, not an independent reviewer verdict.
"""
import argparse
import base64
from collections import Counter
from copy import deepcopy
import hashlib
import itertools
import json
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile
import time
import zlib

ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(kind, address, payload=b""):
    body = struct.pack("!2sBBIHH", b"WC", 1, kind, *address, len(payload)) + payload
    return body + struct.pack("!I", zlib.crc32(body) & 0xffffffff)


def decode(raw, cfg):
    if len(raw) < 16 or zlib.crc32(raw[:-4]) & 0xffffffff != struct.unpack("!I", raw[-4:])[0]:
        return None
    magic, version, kind, epoch, sequence, size = struct.unpack("!2sBBIHH", raw[:12])
    if magic != b"WC" or version != 1 or kind not in (1, 2, 3) or len(raw) != size + 16:
        return None
    if not 0 <= sequence < 2 ** cfg["seq_bits"] or not 0 <= epoch < 2 ** cfg["epoch_bits"]:
        return None
    if cfg["identity"] == "seq-only" and epoch != 0:
        return None
    payload = raw[12:-4]
    if (kind == 1 and not 1 <= size <= cfg["chunk_size"]) or (kind != 1 and size):
        return None
    return kind, (epoch, sequence), payload


def catalog(spec):
    counts, guards, ids = Counter(), {}, []
    clean = [{"delay": spec["baseline"]["manifest"]["config"]["delay_min"]}]
    for item in spec["baseline"]["decisions"]:
        raw = bytes.fromhex(item["wire_hex"])
        counts[raw] += 1
        key = (raw, counts[raw])
        item_id = f"d{item['tx']:06d}" if item["copies"] != clean else None
        guards[key] = (item_id, item)
        if item_id:
            ids.append(item_id)
    return clean, guards, ids


def reference_transfer(spec, selected):
    """Small finite-wire endpoint model; no product protocol/oracle imports."""
    cfg = spec["baseline"]["manifest"]["config"]
    source = base64.b64decode(spec["input_b64"], validate=True)
    assert len(source) <= 64 and cfg["seq_bits"] <= 4, "reference model is deliberately small"
    assert sha(source) == spec["input_sha256"]
    clean, guards, _ = catalog(spec)
    selected = set(selected)
    modulus = 2 ** cfg["seq_bits"]
    chunks = [source[i:i + cfg["chunk_size"]] for i in range(0, len(source), cfg["chunk_size"])]
    frames = [encode(1, (i // modulus if cfg["identity"] == "epoch" else 0, i % modulus), value)
              for i, value in enumerate(chunks)]
    frames.append(encode(2, (len(chunks) // modulus if cfg["identity"] == "epoch" else 0, len(chunks) % modulus)))
    sender = {"base": 0, "next": 0, "pending": {}}
    receiver = {"epoch": 0, "seq": 0, "closed": False, "buffer": {}, "output": bytearray()}
    queue, decisions = [], []
    wire_counts, address_counts = Counter(), Counter()
    now, serial, processed = 0, 0, 0

    def schedule(at, priority, tag, value):
        nonlocal serial
        serial += 1
        queue.append((at, priority, serial, tag, value))

    def transmit(raw):
        kind, address, _ = decode(raw, cfg)
        wire_counts[raw] += 1
        address_counts[(kind, address)] += 1
        item_id, original = guards.get((raw, wire_counts[raw]), (None, None))
        if original is not None and (item_id is None or item_id in selected):
            copies, label = original["copies"], original["rule"]
        else:
            copies, label = clean, None
        decisions.append({"tx": len(decisions) + 1, "at": now, "wire_hex": raw.hex(),
                          "kind": {1: "DATA", 2: "FIN", 3: "ACK"}[kind], "epoch": address[0],
                          "seq": address[1], "nth": address_counts[(kind, address)],
                          "copies": deepcopy(copies), "rule": label})
        for copy in copies:
            if copy["delay"] > cfg["lifetime"]:
                schedule(now + cfg["lifetime"], 1, "expiry", None)
            else:
                changed = bytearray(raw)
                if "flip_byte" in copy:
                    changed[copy["flip_byte"]] ^= 1
                schedule(now + copy["delay"], 0, "arrival", bytes(changed))

    def send_frame(index):
        state = sender["pending"][index]
        state["attempt"] += 1
        transmit(frames[index])
        schedule(now + cfg["timeout"], 2, "timer", (index, state["attempt"]))

    def fill_window():
        while sender["next"] < min(len(frames), sender["base"] + cfg["window"]):
            index = sender["next"]
            sender["next"] += 1
            sender["pending"][index] = {"acked": False, "attempt": 0}
            send_frame(index)

    def advance_receiver():
        receiver["seq"] += 1
        if receiver["seq"] == modulus:
            receiver["seq"] = 0
            if cfg["identity"] == "epoch":
                receiver["epoch"] += 1

    fill_window()
    termination = "drained"
    while queue:
        if processed >= cfg["max_events"]:
            termination = "event_limit"
            break
        queue.sort(key=lambda entry: entry[:3])
        at, _, _, event, value = queue.pop(0)
        if at > cfg["max_time"]:
            termination = "time_limit"
            break
        now, processed = at, processed + 1
        if event == "timer":
            index, attempt = value
            state = sender["pending"].get(index)
            if state is not None and not state["acked"] and state["attempt"] == attempt:
                send_frame(index)
            continue
        if event == "expiry":
            continue
        packet = decode(value, cfg)
        if packet is None:
            continue
        kind, address, payload = packet
        if kind == 3:
            matching = [index for index in sender["pending"] if decode(frames[index], cfg)[1] == address]
            if matching:
                sender["pending"][matching[0]]["acked"] = True
                while sender["base"] in sender["pending"] and sender["pending"][sender["base"]]["acked"]:
                    del sender["pending"][sender["base"]]
                    sender["base"] += 1
                fill_window()
            continue
        if cfg["identity"] == "epoch":
            distance = (address[0] - receiver["epoch"]) * modulus + address[1] - receiver["seq"]
            previous = -cfg["window"] <= distance < 0
        else:
            distance = (address[1] - receiver["seq"]) % modulus
            previous = 1 <= (receiver["seq"] - address[1]) % modulus <= cfg["window"]
        if previous:
            transmit(encode(3, address))
            continue
        if receiver["closed"] or not 0 <= distance < cfg["window"]:
            continue
        receiver["buffer"].setdefault(address, (kind, payload))
        transmit(encode(3, address))
        frontier = (receiver["epoch"], receiver["seq"])
        while frontier in receiver["buffer"]:
            buffered_kind, buffered_payload = receiver["buffer"].pop(frontier)
            if buffered_kind == 2:
                receiver["closed"] = True
                advance_receiver()
                break
            receiver["output"].extend(buffered_payload)
            advance_receiver()
            frontier = (receiver["epoch"], receiver["seq"])
    return {"recovered": bytes(receiver["output"]), "decisions": decisions,
            "termination": termination, "protocol_complete": sender["base"] == len(frames) and receiver["closed"]}


def byte_signature(source, recovered):
    if source == recovered:
        return None
    mismatch = next((i for i, (left, right) in enumerate(zip(source, recovered)) if left != right), min(len(source), len(recovered)))
    return {"predicate": "exact-completed-output-v1",
            "failure_class": "length_shortfall" if len(recovered) < len(source) else "length_excess" if len(recovered) > len(source) else "byte_substitution",
            "input_bytes": len(source), "recovered_bytes": len(recovered), "recovered_sha256": sha(recovered),
            "first_mismatch": mismatch, "expected_byte": source[mismatch] if mismatch < len(source) else None,
            "actual_byte": recovered[mismatch] if mismatch < len(recovered) else None}


def classify(source, reference, target):
    if reference["termination"] != "drained" or not reference["protocol_complete"]:
        return "unknown"
    value = byte_signature(source, reference["recovered"])
    return "pass" if value is None else "target_failure" if value == target else "different_failure"


def check_actual(bundle, spec, reference):
    source = base64.b64decode(spec["input_b64"], validate=True)
    assert (bundle / "input.bin").read_bytes() == source
    output = (bundle / "recovered.bin").read_bytes()
    assert output == reference["recovered"], "independent state model disagrees with actual bytes"
    manifest = json.loads((bundle / "manifest.json").read_text())
    assert manifest["config"] == spec["baseline"]["manifest"]["config"]
    for key in ("termination", "protocol_complete"):
        assert manifest["stats"][key] == reference[key]
    decisions = json.loads((bundle / "decisions.json").read_text())["decisions"]
    assert decisions == reference["decisions"], "independent exact wire policy/endpoint trace disagrees"
    for decision in decisions:
        packet = decode(bytes.fromhex(decision["wire_hex"]), manifest["config"])
        assert packet is not None, "wire CRC/header rejected by independent parser"
    events = [json.loads(line) for line in (bundle / "events.jsonl").read_text().splitlines()]
    stream = bytearray()
    closes = sender_closes = 0
    for number, event in enumerate(events):
        assert event["id"] == number
        if event["event"] == "deliver":
            assert not closes and event["offset"] == len(stream)
            value = base64.b64decode(event["payload_b64"], validate=True)
            assert len(value) == event["payload_bytes"] and value
            stream.extend(value)
        elif event["event"] == "receiver_complete":
            closes += 1
            assert event["bytes"] == len(stream)
        elif event["event"] == "sender_complete":
            sender_closes += 1
    assert bytes(stream) == output
    if reference["protocol_complete"]:
        assert closes == sender_closes == 1
    return {"recovered_hex": output.hex(), "recovered_sha256": sha(output), "wire_transmissions": len(decisions),
            "decisions_sha256": sha((bundle / "decisions.json").read_bytes()),
            "events_sha256": sha((bundle / "events.jsonl").read_bytes())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("choose a fresh output directory")
    args.output.mkdir(parents=True)
    started = time.perf_counter()
    command_count, rows, summaries = 0, [], []
    with (args.output / "commands.jsonl").open("w", encoding="utf-8") as commands:
        def cli(expected, *parts):
            nonlocal command_count
            argv = [sys.executable, "-m", "window_courier", *map(str, parts), "--json"]
            process = subprocess.run(argv, cwd=ROOT, text=True, capture_output=True)
            command_count += 1
            commands.write(json.dumps({"argv": argv, "exit_code": process.returncode,
                                       "stdout": process.stdout, "stderr": process.stderr}, sort_keys=True) + "\n")
            commands.flush()
            assert process.returncode == expected, process.stdout + process.stderr
            return json.loads(process.stdout)

        for label, filename, timeout, bound, noise in (
            ("data", "wrap-alias.json", 50, 100000, True),
            ("ack", "ack-alias.json", 30, 100000, True),
            ("bounded-ack", "ack-alias.json", 30, 50, False)):
            folder = args.output / label
            folder.mkdir()
            source = bytes(range(12))
            (folder / "source.bin").write_bytes(source)
            faults = json.loads((ROOT / "examples" / filename).read_text())
            if noise:
                faults["rules"] += [{"match": {"tx": tx}, "copies": [{"delay": 1}, {"delay": 101}],
                                     "label": "irrelevant-expired-copy"} for tx in (2, 4, 6, 8)]
            (folder / "faults.json").write_text(json.dumps(faults, indent=2) + "\n")
            cli(3, "simulate", folder / "source.bin", "-o", folder / "source", "--identity", "seq-only",
                "--seq-bits", 2, "--window", 2, "--chunk-size", 1, "--delay-max", 1,
                "--timeout", timeout, "--max-time", bound, "--faults", folder / "faults.json")
            cli(0, "witness-export", folder / "source", "-o", folder / "witness.json")
            spec = json.loads((folder / "witness.json").read_text())
            _, _, ids = catalog(spec)
            known = bytes.fromhex("000102030005060708090a0b" if label == "data" else "0001020308050a0b")
            assert spec["target"] == byte_signature(source, known)
            assert spec["selected"] == ids
            initial = reference_transfer(spec, ids)
            check_actual(folder / "source", spec, initial)
            truth = {}
            for size in range(len(ids) + 1):
                for chosen in itertools.combinations(ids, size):
                    selected = list(chosen)
                    reference = reference_transfer(spec, selected)
                    outcome = classify(source, reference, spec["target"])
                    truth[tuple(selected)] = outcome
                    edited = deepcopy(spec)
                    edited["selected"] = selected
                    with tempfile.TemporaryDirectory(dir=folder) as scratch:
                        scratch = Path(scratch)
                        (scratch / "selection.json").write_text(json.dumps(edited))
                        result = cli(0 if outcome == "target_failure" else 5 if outcome == "unknown" else 3,
                                     "witness-run", scratch / "selection.json", "-o", scratch / "run")
                        facts = check_actual(scratch / "run", edited, reference)
                        assert result["observation"]["outcome"] == outcome
                        assert result["observation"]["signature"] == byte_signature(source, reference["recovered"])
                    rows.append({"case": label, "selected": selected, "outcome": outcome,
                                 "termination": reference["termination"], "protocol_complete": reference["protocol_complete"], **facts})
            reduction_expected = 5 if label == "bounded-ack" else 0
            reduced = cli(reduction_expected, "reduce", folder / "witness.json", "-o", folder / "reduction", "--max-runs", 100)
            cert = json.loads((folder / "reduction/certificate.json").read_text())
            best = cert["best_selected"]
            assert truth[tuple(best)] == "target_failure"
            neighbors = {removed: truth[tuple(item for item in best if item != removed)] for removed in best}
            one_minimal = all(value in {"pass", "different_failure"} for value in neighbors.values())
            assert (cert["status"] == "one_minimal") == one_minimal
            for item in cert["neighbors"]:
                assert item["outcome"] == neighbors[item["removed"]]
            check_actual(folder / "reduction/best", spec, reference_transfer(spec, best))
            cli(reduction_expected, "verify-reduction", folder / "reduction", "--witness", folder / "witness.json")
            cli(3, "replay", folder / "reduction/best", "-o", folder / "best-replay")
            minima = min(len(selection) for selection, outcome in truth.items() if outcome == "target_failure")
            summary = {"case": label, "catalog_size": len(ids), "subsets_actually_executed": len(truth),
                       "outcome_counts": dict(Counter(truth.values())), "retained": best,
                       "reducer_status": reduced["status"], "reducer_runs": cert["runs_used"],
                       "neighbors": neighbors, "smallest_observed_target_size": minima,
                       "exhaustive_global_minimum_size": minima if "unknown" not in truth.values() else None,
                       "production_global_minimum_claimed": cert["global_minimum_claimed"]}
            summaries.append(summary)
            print(json.dumps(summary, sort_keys=True), flush=True)
    (args.output / "subset-results.jsonl").write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows))
    report = {"ok": True, "independent_model_imports_product": False, "author_test_not_independent_review": True,
              "cases": summaries, "subsets_actually_executed": len(rows), "cli_commands_executed": command_count,
              "elapsed_seconds": round(time.perf_counter() - started, 6), "python": platform.python_version(),
              "platform": platform.platform(), "script_sha256": sha(Path(__file__).read_bytes()),
              "limitations": ["small source <=64 bytes and sequence bits <=4", "finite fixed-input subset neighborhoods only",
                              "temporary per-subset bundles are checked then discarded; rows retain byte/wire/event hashes and raw CLI stdout",
                              "not an independent reviewer verdict or a general protocol proof"]}
    (args.output / "summary.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"ok": True, "subsets": len(rows), "commands": command_count}, sort_keys=True))


if __name__ == "__main__":
    main()
