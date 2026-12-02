"""Complete standard-library command line workflow."""
import argparse
import json
from pathlib import Path
import sys
from . import __version__
from .bundle import load_bundle, read_json, read_payload, replay_bundle, write_bundle
from .config import Config, CourierError
from .faults import ReplayError
from .oracle import verify_directory
from .render import timeline
from .reduction import reduce_witness
from .reduction_verify import verify_reduction
from .simulation import simulate
from .witness import edit_witness, execute, export_witness, parse_witness, replay_original, write_json_new


def parser():
    root = argparse.ArgumentParser(prog="window-courier", description="Finite-sequence Selective Repeat: real bytes, exact fault replay, independent oracle.",
        epilog="Simulation only. Default wire identity is explicit finite epoch + sequence; seq-only is an unsafe baseline.")
    root.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = root.add_subparsers(dest="command", required=True)
    run = sub.add_parser("simulate", help="transfer a real byte file through a faulted simulated link")
    run.add_argument("input", type=Path, help="source file, <=16 MiB; included in saved bundle")
    run.add_argument("--output", "-o", required=True, type=Path, help="new non-existing run directory")
    run.add_argument("--faults", type=Path, help="JSON fault script; first matching rule overrides RNG")
    for name, default, help_text in (
        ("seq-bits", 3, "finite sequence width 1..16"), ("epoch-bits", 16, "visible finite epoch width 1..32; never reused"),
        ("window", 4, "window at most half sequence space"), ("chunk-size", 64, "DATA bytes 1..65535; FIN uses one identity"),
        ("timeout", 25, "per-frame fixed RTO in ticks"), ("seed", 1, "nonnegative random seed"),
        ("delay-min", 1, "minimum random delay in ticks"), ("delay-max", 5, "maximum random delay in ticks"),
        ("lifetime", 100, "copies delayed >L expire; ==L arrive"), ("max-time", 100000, "simulation time limit; incomplete on budget stop"),
        ("max-events", 200000, "processed scheduled-event limit")):
        run.add_argument(f"--{name}", type=int, default=default, help=f"{help_text} (default: {default})")
    for name, help_text in (("data-loss", "DATA/FIN loss probability"), ("ack-loss", "ACK loss probability"),
                            ("duplicate", "one-extra-copy probability"), ("corrupt", "per-copy single-bit CRC-breaking probability")):
        run.add_argument(f"--{name}", type=float, default=0.0, help=f"{help_text}, 0..1")
    run.add_argument("--identity", choices=("epoch", "seq-only"), default="epoch", help="explicit epoch protection or unsafe modulo-only baseline")
    replay = sub.add_parser("replay", help="reexecute bundle with exactly recorded wire/decision trace")
    replay.add_argument("bundle", type=Path)
    replay.add_argument("--output", "-o", type=Path, required=True, help="new replay directory")
    verify = sub.add_parser("verify", help="independently reread original/recovered bytes, events and hashes")
    verify.add_argument("bundle", type=Path)
    verify.add_argument("--source", type=Path, help="independent original file, also checked against archived input")
    inspect = sub.add_parser("inspect", help="read compact actual-event ledger")
    inspect.add_argument("bundle", type=Path)
    inspect.add_argument("--event", help="event filter, e.g. timeout, deliver, ack_ignored")
    inspect.add_argument("--limit", type=int, default=30, help="1..10000 displayed rows")
    render = sub.add_parser("render", help="export exact-event SVG diagram, not screenshot")
    render.add_argument("bundle", type=Path)
    render.add_argument("--output", "-o", type=Path, required=True, help="new .svg file")
    render.add_argument("--limit", type=int, default=30, help="1..120 first transmissions")
    export = sub.add_parser("witness-export", help="export a bound completed-byte-failure witness and wire guards")
    export.add_argument("bundle", type=Path)
    export.add_argument("--output", "-o", required=True, type=Path, help="new portable witness JSON")
    edit = sub.add_parser("witness-edit", help="save a selection edit; immutable input/config/failure remain bound")
    edit.add_argument("witness", type=Path)
    edit.add_argument("--output", "-o", required=True, type=Path, help="new edited witness JSON")
    edit.add_argument("--disable", action="append", default=[], metavar="ID", help="remove whole intervention, repeatable")
    edit.add_argument("--enable", action="append", default=[], metavar="ID", help="restore whole intervention, repeatable")
    witness_run = sub.add_parser("witness-run", help="reopen, validate original and execute edited wire-guarded witness")
    witness_run.add_argument("witness", type=Path)
    witness_run.add_argument("--output", "-o", required=True, type=Path, help="new ordinary replayable run bundle")
    reduce = sub.add_parser("reduce", help="delete interventions while preserving exact failure; bounded local certificate")
    reduce.add_argument("witness", type=Path)
    reduce.add_argument("--output", "-o", required=True, type=Path, help="new directory containing original, best and certificate")
    reduce.add_argument("--max-runs", type=int, default=100, help="0..10000 actual simulations, including baseline; unknown on exhaustion")
    audit = sub.add_parser("verify-reduction", help="reexecute certificate wire decisions and final single-deletion neighbors")
    audit.add_argument("reduction", type=Path)
    audit.add_argument("--witness", type=Path, help="optional independently retained original/edited witness anchor")
    audit.add_argument("--max-runs", type=int, default=100, help="verification's own simulation budget, 0..10000")
    for item in (run, replay, verify, inspect, render, export, edit, witness_run, reduce, audit):
        item.add_argument("--json", action="store_true", help="machine-readable stdout")
    return root


def _summary(report, stats, output=None, replay=False):
    result = {"oracle": report, "stats": stats}
    if output is not None:
        result["output"] = str(output)
    if replay:
        result["replay_identical"] = True
    return result


def _human(report, stats, output=None, replay=False):
    print(f"WINDOW COURIER  {'VERIFIED' if report['ok'] else 'FAILED / INCOMPLETE'}")
    if replay:
        print("Replay: exact decisions, event log, recovered bytes and statistics match")
    print(f"Bytes: {report['recovered_bytes']} / {report['source_bytes']}  |  exact: {report['bytes_equal']}")
    print(f"Transfer: {stats.get('completion_tick')} ticks  |  channel: {stats.get('termination')}  |  seq wraps: {stats.get('sequence_wraps')}")
    print(f"Retransmissions: {stats.get('retransmissions')}  |  dropped: {stats.get('losses')}  |  duplicates: {stats.get('duplicate_copies')}")
    print(f"Goodput: {stats.get('goodput_bytes_per_tick', 0):.4f} bytes/tick (simulation)")
    print(f"SHA-256: {report['source_sha256']}")
    for error in report["errors"]:
        print(f"  ! {error}")
    if output is not None:
        print(f"Bundle: {output}")


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command in {"witness-export", "witness-edit", "witness-run", "reduce"}:
            if args.output.exists() or args.output.is_symlink():
                raise CourierError(f"output already exists: {args.output}; choose a fresh path")
        if args.command == "witness-export":
            spec, catalog = export_witness(args.bundle)
            write_json_new(args.output, spec)
            value = {"output": str(args.output), "binding_sha256": spec["binding_sha256"],
                     "target": spec["target"], "selected": spec["selected"], "catalog": catalog}
            if args.json:
                print(json.dumps(value, sort_keys=True))
            else:
                print(f"Saved bound witness: {args.output}")
                print(f"Failure: {spec['target']['failure_class']} at byte {spec['target']['first_mismatch']}")
                print(f"Interventions: {len(catalog)}; remove one complete copy vector to restore one clean copy")
                for row in catalog:
                    print(f"  {row['id']}  {row['kind']} e{row['epoch']}:s{row['seq']}  wire occurrence {row['wire_nth']}  copies={row['copies']}")
            return 0
        if args.command == "witness-edit":
            if not args.disable and not args.enable:
                raise CourierError("witness-edit requires at least one --disable or --enable")
            spec = edit_witness(read_json(args.witness), args.disable, args.enable)
            write_json_new(args.output, spec)
            value = {"output": str(args.output), "selected": spec["selected"],
                     "binding_sha256": spec["binding_sha256"], "execution_performed": False}
            print(json.dumps(value, sort_keys=True) if args.json else
                  f"Saved {args.output}; {len(spec['selected'])} interventions enabled. Reopen with witness-run to execute.")
            return 0
        if args.command == "witness-run":
            witness = parse_witness(read_json(args.witness))
            replay_original(witness)
            result, record = execute(witness)
            write_bundle(args.output, witness.payload, result)
            write_json_new(args.output / "witness-observation.json", record)
            outcome = record["observation"]["outcome"]
            value = {"output": str(args.output), "simulations_executed": 2, **record}
            if args.json:
                print(json.dumps(value, sort_keys=True))
            else:
                print(f"Witness: {outcome}; {len(record['matches'])}/{len(record['selected'])} guards matched")
                print(f"Failure binding: {witness.spec['target']['failure_class']} / {witness.spec['target']['recovered_sha256']}")
                print(f"Saved replayable bundle: {args.output}")
            return 0 if outcome == "target_failure" else 5 if outcome == "unknown" else 3
        if args.command == "reduce":
            cert = reduce_witness(read_json(args.witness), args.output, args.max_runs)
            value = {key: cert[key] for key in ("status", "reason", "runs_used", "max_runs", "initial_selected",
                     "best_selected", "target", "neighborhood", "global_minimum_claimed")}
            value["output"] = str(args.output)
            if args.json:
                print(json.dumps(value, sort_keys=True))
            else:
                retained = len(cert["best_selected"]) if cert["best_selected"] is not None else "unverified"
                print(f"Reduction: {cert['status']}; {retained}/{len(cert['initial_selected'])} interventions retained")
                print(f"Actual simulations: {cert['runs_used']}/{cert['max_runs']}; reason: {cert['reason']}")
                print("Claim scope: removal of one whole intervention; global minimum is not claimed")
                print(f"Certificate and original/best bundles: {args.output}")
            return 0 if cert["status"] == "one_minimal" else 5 if cert["status"] == "unknown" else 3
        if args.command == "verify-reduction":
            value = verify_reduction(args.reduction, args.max_runs, args.witness)
            if args.json:
                print(json.dumps(value, sort_keys=True))
            else:
                print(f"Certificate: {value['status']}; integrity verified: {value['integrity_verified']}")
                print(f"1-minimal verified: {value['one_minimal_verified']}; fresh simulations: {value['runs_executed']}")
                if value["reason"]:
                    print(f"Reason: {value['reason']}")
            return 0 if value["status"] == "one_minimal" else 5 if value["status"] == "unknown" else 3
        if args.command == "simulate":
            if args.output.exists():
                raise CourierError(f"output already exists: {args.output}; choose a fresh directory")
            config = Config(**{key: getattr(args, key) for key in Config.__dataclass_fields__})
            payload = read_payload(args.input)
            result = simulate(payload, config, read_json(args.faults) if args.faults else None)
            report = write_bundle(args.output, payload, result, args.input.name)
            if args.json:
                print(json.dumps(_summary(report, result.stats, args.output), sort_keys=True))
            else:
                _human(report, result.stats, args.output)
                if config.identity == "seq-only":
                    print("Identity: unsafe seq-only baseline; lifetime alone does not prevent wrap aliasing")
            return 0 if report["ok"] else 3
        if args.command == "replay":
            result, report = replay_bundle(args.bundle, args.output)
            if args.json:
                print(json.dumps(_summary(report, result.stats, args.output, True), sort_keys=True))
            else:
                _human(report, result.stats, args.output, True)
            return 0 if report["ok"] else 3
        if args.command == "verify":
            report = verify_directory(args.bundle, args.source)
            if args.json:
                print(json.dumps(report, sort_keys=True))
            else:
                print(f"Independent oracle: {'PASS' if report['ok'] else 'FAIL'}; {report['recovered_bytes']}/{report['source_bytes']} bytes")
                for error in report["errors"]:
                    print(f"  ! {error}")
            return 0 if report["ok"] else 3
        manifest, _, _ = load_bundle(args.bundle)
        events = [json.loads(line) for line in (args.bundle / "events.jsonl").read_text(encoding="utf-8").splitlines()]
        if args.command == "inspect":
            if not 1 <= args.limit <= 10000:
                raise CourierError("inspect limit must be in [1, 10000]")
            selection = [e for e in events if args.event is None or e["event"] == args.event][:args.limit]
            if args.json:
                print(json.dumps({"stats": manifest["stats"], "events": selection}, sort_keys=True))
            else:
                print("   TICK     ID  EVENT                 WIRE / DETAILS")
                for event in selection:
                    identity = f"{event.get('kind', '')} e{event['epoch']}:s{event['seq']}" if "seq" in event else ""
                    details = event.get("reason", "")
                    if "offset" in event:
                        details = f"offset={event['offset']} bytes={event['payload_bytes']}"
                    print(f"{event['at']:7d} {event['id']:6d}  {event['event']:<21} {identity} {details}".rstrip())
                print(f"Displayed {len(selection)} of {len(events)} events; full ledger: {args.bundle / 'events.jsonl'}")
            return 0
        if not 1 <= args.limit <= 120:
            raise CourierError("render limit must be in [1, 120]")
        if args.output.exists():
            raise CourierError(f"output already exists: {args.output}")
        if args.output.suffix.lower() != ".svg":
            raise CourierError("render output must use .svg")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(timeline(events, manifest["stats"], args.limit), encoding="utf-8")
        print(json.dumps({"output": str(args.output), "type": "observed-event SVG"}) if args.json else f"Wrote observed-event SVG: {args.output}")
        return 0
    except ReplayError as exc:
        code, message = 4, str(exc)
    except (CourierError, OSError, ValueError, KeyError, TypeError) as exc:
        code, message = 2, str(exc)
    print(json.dumps({"error": message, "exit_code": code}, sort_keys=True) if args.json else f"window-courier: {message}", file=sys.stderr)
    return code
