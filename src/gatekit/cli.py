"""CLI entrypoint for GateKit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from gatekit.orchestrator import GateKit, GateKitConfig


def _cmd_init(args: argparse.Namespace) -> int:
    cfg = GateKitConfig(
        session_id=args.session,
        allowed_paths=args.allow or ["**"],
        protected_paths=args.protect or ["tests/**", ".github/**"],
        max_files_changed=args.max_files,
        max_diff_lines=args.max_diff,
        require_spec=args.require_spec,
    )
    kit = GateKit(Path(args.repo), config=cfg)
    path = kit.init(reset=args.reset)
    print(f"Initialized GateKit triad at {path}")
    return 0


def _cmd_preflight(args: argparse.Namespace) -> int:
    kit = GateKit(Path(args.repo))
    decision = kit.preflight_file(
        args.path,
        added_lines=args.added_lines,
        require_spec=True if args.require_spec else None,
    )
    print(json.dumps(decision.to_dict(), indent=2))
    return 0 if decision.allowed else 2


def _cmd_run(args: argparse.Namespace) -> int:
    cmd = args.cmd[1:] if args.cmd and args.cmd[0] == "--" else args.cmd
    kit = GateKit(Path(args.repo))
    outcome = kit.run_checked_command(cmd, command_kind=args.kind)
    if not outcome["allowed"]:
        print(json.dumps(outcome, indent=2), file=sys.stderr)
        return 2
    if outcome["stdout"]:
        sys.stdout.write(outcome["stdout"])
    if outcome["stderr"]:
        sys.stderr.write(outcome["stderr"])
    return int(outcome["exit_code"])


def _cmd_verify(args: argparse.Namespace) -> int:
    kit = GateKit(Path(args.repo))
    draft = sys.stdin.read() if args.draft == "-" else Path(args.draft).read_text(encoding="utf-8")
    result = kit.verify_emission(draft)
    print(json.dumps(result.to_dict(), indent=2) if args.json else result.format_feedback())
    return 0 if result.passed else 2


def _cmd_report(args: argparse.Namespace) -> int:
    kit = GateKit(Path(args.repo))
    print(json.dumps(kit.report().to_dict(), indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gatekit",
        description="Unified AI Agent Triad Orchestrator (ScopeGate + SagaGate + GroundGate + ReplayGate)",
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_init = sub.add_parser("init", help="Initialize GateKit triad config & ledgers")
    p_init.add_argument("--repo", default=".")
    p_init.add_argument("--session", default="default")
    p_init.add_argument("--allow", action="append", default=None)
    p_init.add_argument("--protect", action="append", default=None)
    p_init.add_argument("--max-files", type=int, default=10)
    p_init.add_argument("--max-diff", type=int, default=400)
    p_init.add_argument("--require-spec", action="store_true", help="Require SpecMesh Phase 0 pass before coding")
    p_init.add_argument("--reset", action="store_true")
    p_init.set_defaults(func=_cmd_init)

    p_pre = sub.add_parser("preflight", help="Phase 0/1 SpecMesh + ScopeGate check")
    p_pre.add_argument("--repo", default=".")
    p_pre.add_argument("--path", required=True)
    p_pre.add_argument("--added-lines", type=int, default=0)
    p_pre.add_argument("--require-spec", action="store_true", help="Enforce SpecMesh Phase 0 gate")
    p_pre.set_defaults(func=_cmd_preflight)

    p_run = sub.add_parser("run", help="Scope-check, execute, and record command")
    p_run.add_argument("--repo", default=".")
    p_run.add_argument("--kind", choices=["test", "build", "command"], default=None)
    p_run.add_argument("cmd", nargs=argparse.REMAINDER)
    p_run.set_defaults(func=_cmd_run)

    p_ver = sub.add_parser("verify", help="Phase 3 GroundGate pre-emission verification")
    p_ver.add_argument("--repo", default=".")
    p_ver.add_argument("--draft", default="-")
    p_ver.add_argument("--json", action="store_true")
    p_ver.set_defaults(func=_cmd_verify)

    p_rep = sub.add_parser("report", help="Print ReplayGate reliability scorecard")
    p_rep.add_argument("--repo", default=".")
    p_rep.set_defaults(func=_cmd_report)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
