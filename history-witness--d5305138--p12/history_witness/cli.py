"""CLI with child-process wall-clock isolation for check and replay."""
import argparse
import json
import multiprocessing
from pathlib import Path
import sys
from time import monotonic
from .history import read_history, parse_records, loads, HistoryError
from .search import check, Limits
from .io import write_json
from .replay import replay, WitnessError


def _worker(connection, action, payload, options):
    try:
        if action == "check":
            result = check(parse_records(payload), Limits(**options["limits"]),
                           memo=options["memo"], partition=options["partition"])
        else:
            result = replay(payload)
        connection.send({"ok": result})
    except Exception as exc:
        connection.send({"error": f"{type(exc).__name__}: {exc}"})
    finally:
        connection.close()


def isolated(action, payload, seconds, **options):
    # Spawn avoids inheriting thread state; blocking plugin imports/steps cannot
    # keep the parent alive after the declared wall-time budget.
    start = monotonic()
    context = multiprocessing.get_context("spawn")
    parent, child = context.Pipe(duplex=False)
    process = context.Process(target=_worker, args=(child, action, payload, options), daemon=True)
    process.start()
    child.close()
    try:
        remaining = max(0.0, seconds - (monotonic() - start))
        if not parent.poll(remaining):
            return {"status": "unknown", "reason": "wall_time_budget",
                    "stats": {"elapsed_seconds": round(monotonic() - start, 6), "worker_terminated": True}}
        try:
            message = parent.recv()
        except EOFError as exc:
            raise HistoryError("checker worker exited without a result") from exc
        if "error" in message:
            raise HistoryError(message["error"])
        return message["ok"]
    finally:
        if process.is_alive():
            process.terminate()
        process.join(timeout=0.5)
        if process.is_alive():
            process.kill()
            process.join(timeout=0.5)
        parent.close()


def isolated_check(history, limits, memo=True, partition="auto"):
    result = isolated("check", list(history.records), limits.seconds,
                      limits=vars(limits), memo=memo, partition=partition)
    result.setdefault("history_sha256", history.digest)
    return result


def _limits(args):
    limits = Limits(args.max_states, args.max_steps, args.max_seconds)
    limits.validate()
    return limits


def _budget(parser):
    parser.add_argument("--allow-plugin", action="store_true", help="allow trusted python: model code declared by the input")
    parser.add_argument("--max-states", type=int, default=200000)
    parser.add_argument("--max-steps", type=int, default=1000000)
    parser.add_argument("--max-seconds", type=float, default=10.0)


def _model_permission(name, allowed):
    if isinstance(name, str) and name.startswith("python:") and not allowed:
        raise HistoryError("history requests executable plugin code; pass --allow-plugin only for a trusted model")


def _distinct_paths(inputs, outputs):
    source = {Path(p).resolve() for p in inputs if p}
    targets = [Path(p).resolve() for p in outputs if p]
    if len(set(targets)) != len(targets) or source & set(targets):
        raise HistoryError("output paths must be distinct and must not overwrite an input")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="history-witness", description="Check finite concurrent histories and independently replay certificates.")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("check", help="search for a legal sequential witness")
    p.add_argument("history")
    p.add_argument("--model", help="must match the model declared in history; never silently reinterpret")
    p.add_argument("--output", help="write full machine-readable analysis")
    p.add_argument("--witness", help="write standalone witness on success")
    p.add_argument("--svg", help="write SVG interval sheet")
    p.add_argument("--no-memo", action="store_true")
    p.add_argument("--partition", choices=("auto", "off"), default="auto")
    _budget(p)
    p = commands.add_parser("replay", help="verify a standalone witness without search")
    p.add_argument("witness")
    p.add_argument("--allow-plugin", action="store_true")
    p.add_argument("--output")
    p.add_argument("--max-seconds", type=float, default=10.0)
    p = commands.add_parser("minimize", help="reduce an exhausted failure by deleting operations")
    p.add_argument("history")
    p.add_argument("--output", required=True, help="reduced JSONL history")
    p.add_argument("--report", required=True, help="reduction certificate/report JSON")
    p.add_argument("--dependencies", help="explicit requires declaration bound to this history; default is formal deletion")
    p.add_argument("--output-dependencies", help="write projected declaration bound to the reduced history")
    p.add_argument("--max-checks", type=int, default=200)
    p.add_argument("--total-seconds", type=float, default=30.0)
    _budget(p)
    p = commands.add_parser("verify-reduction", help="reopen and recheck a reduction's finite-history/minimality claims")
    p.add_argument("history", help="original history")
    p.add_argument("reduced", help="saved reduced history")
    p.add_argument("report", help="saved reduction report")
    p.add_argument("--dependencies", help="optional original declaration to compare with the report")
    p.add_argument("--output", help="write verification result JSON")
    p.add_argument("--max-checks", type=int, default=200)
    p.add_argument("--total-seconds", type=float, default=30.0)
    _budget(p)
    p = commands.add_parser("render", help="render an existing history and optional analysis")
    p.add_argument("history")
    p.add_argument("--analysis")
    p.add_argument("--output", required=True)
    p = commands.add_parser("record", help="record real threaded locked/racy workloads")
    p.add_argument("--kind", choices=("cas", "queue", "set"), default="cas")
    p.add_argument("--implementation", choices=("locked", "racy"), default="locked")
    p.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            _distinct_paths([args.history], [args.output, args.witness, args.svg])
            h = read_history(args.history)
            _model_permission(h.meta["model"], args.allow_plugin)
            if args.model and args.model != h.meta["model"]:
                raise HistoryError("--model disagrees with the history meta record")
            result = isolated_check(h, _limits(args), not args.no_memo, args.partition)
            if args.output:
                write_json(args.output, result)
            if args.witness:
                certificate = result.get("witness", {"format": "history-witness-no-certificate/v1",
                    "status": result["status"], "reason": result["reason"], "history_sha256": h.digest})
                write_json(args.witness, certificate)
            if args.svg:
                from .render import write_svg
                write_svg(args.svg, h, result)
            # Full output on stdout makes pipelines usable even without --output.
            print(json.dumps(result, ensure_ascii=False, sort_keys=True))
            return {"linearizable": 0, "nonlinearizable": 1, "unknown": 2}[result["status"]]
        if args.command == "replay":
            _distinct_paths([args.witness], [args.output])
            Limits(seconds=args.max_seconds).validate()
            payload = loads(Path(args.witness).read_text(encoding="utf-8"))
            _model_permission(payload.get("model") if isinstance(payload, dict) else None, args.allow_plugin)
            result = isolated("replay", payload, args.max_seconds)
            if args.output:
                write_json(args.output, result)
            print(json.dumps(result, ensure_ascii=False, sort_keys=True))
            return 2 if result.get("status") == "unknown" else 0
        if args.command == "minimize":
            _distinct_paths([args.history, args.dependencies], [args.output, args.report, args.output_dependencies])
            from .reduce import minimize
            from .dependencies import read_dependencies
            if args.output_dependencies and not args.dependencies:
                raise HistoryError("--output-dependencies requires --dependencies")
            h = read_history(args.history)
            _model_permission(h.meta["model"], args.allow_plugin)
            declaration = read_dependencies(args.dependencies) if args.dependencies else None
            report, reduced = minimize(h, _limits(args), args.max_checks, args.total_seconds, isolated_check,
                                       dependencies=declaration)
            if report["status"] == "nonlinearizable":
                reduced.write(args.output)
            else:
                write_json(args.output, {"format": "history-witness-no-reduced-history/v1",
                    "status": report["status"], "reason": report["reason"], "history_sha256": h.digest})
            if args.output_dependencies:
                write_json(args.output_dependencies, report.get("projected_dependencies") or
                           {"format": "history-witness-no-dependencies/v1", "status": report["status"]})
            write_json(args.report, report)
            print(json.dumps(report, ensure_ascii=False, sort_keys=True))
            return 0 if report["minimality"] in ("one_minimal", "dependency_closed_one_minimal") else 2
        if args.command == "verify-reduction":
            _distinct_paths([args.history, args.reduced, args.report, args.dependencies], [args.output])
            from .reduce import verify_reduction
            from .dependencies import read_dependencies
            original, reduced = read_history(args.history), read_history(args.reduced)
            _model_permission(original.meta["model"], args.allow_plugin)
            report = loads(Path(args.report).read_text(encoding="utf-8"))
            declaration = read_dependencies(args.dependencies) if args.dependencies else None
            result = verify_reduction(original, reduced, report, _limits(args), args.max_checks,
                                      args.total_seconds, isolated_check, dependencies=declaration)
            if args.output:
                write_json(args.output, result)
            print(json.dumps(result, ensure_ascii=False, sort_keys=True))
            return 2 if result["status"] == "unknown" else 0
        if args.command == "render":
            _distinct_paths([args.history, args.analysis], [args.output])
            from .render import write_svg
            h = read_history(args.history)
            analysis = loads(Path(args.analysis).read_text(encoding="utf-8")) if args.analysis else None
            write_svg(args.output, h, analysis)
            print(json.dumps({"rendered": args.output, "operations": len(h.operations)}))
            return 0
        if args.command == "record":
            from .record import record_demo
            h = record_demo(args.kind, args.implementation)
            h.write(args.output)
            print(json.dumps({"recorded": args.output, "operations": len(h.operations), "clock": h.meta["clock"]}))
            return 0
    except (HistoryError, WitnessError, OSError, ValueError, TypeError, RecursionError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
