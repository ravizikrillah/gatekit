"""Unified orchestrator wiring ScopeGate, GroundGate, ReplayGate, and SagaGate."""

from __future__ import annotations

import json
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from groundgate import CompileResult, GroundGate
from replaygate import ReliabilityReport, ReplayVCR
from scopegate import ScopeContract, ScopeDecision, ScopeGate
from specmesh import SpecMesh


@dataclass(frozen=True)
class GateKitConfig:
    """Unified configuration for the AI agent safety & grounding triad."""

    session_id: str = "default"
    allowed_paths: list[str] = field(default_factory=lambda: ["**"])
    protected_paths: list[str] = field(default_factory=lambda: ["tests/**", ".github/**"])
    max_files_changed: int = 10
    max_diff_lines: int = 400
    sagagate_contracts: str = "sagagate.yaml"
    require_spec: bool = False

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)

    @classmethod
    def from_file(cls, path: Path) -> GateKitConfig:
        return cls(**json.loads(path.read_text(encoding="utf-8")))


class GateKit:
    """Coordinates pre-execution scope, command execution, pre-emission grounding, and replay."""

    def __init__(self, repo_root: Path, config: GateKitConfig | None = None) -> None:
        self.repo_root = repo_root.resolve()
        cfg_path = self.repo_root / ".gatekit" / "config.json"
        if config is not None:
            self.config = config
        elif cfg_path.exists():
            self.config = GateKitConfig.from_file(cfg_path)
        else:
            self.config = GateKitConfig()

        self.scope = ScopeGate(
            self.repo_root,
            ScopeContract(
                allowed_paths=self.config.allowed_paths,
                protected_paths=self.config.protected_paths,
                max_files_changed=self.config.max_files_changed,
                max_diff_lines=self.config.max_diff_lines,
            ),
        )
        self.ground = GroundGate(self.repo_root)
        self.replay = ReplayVCR(self.repo_root, session_id=self.config.session_id)

    def init(self, reset: bool = False) -> Path:
        cfg_path = self.repo_root / ".gatekit" / "config.json"
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        if reset or not cfg_path.exists():
            cfg_path.write_text(self.config.to_json() + "\n", encoding="utf-8")
        self.ground.ledger.init(reset=reset)
        self.replay.init(reset=reset)
        return cfg_path

    def preflight_file(
        self, path: str, added_lines: int = 0, require_spec: bool | None = None
    ) -> ScopeDecision:
        """Phase 0 (SpecMesh) + Phase 1 (ScopeGate): Validate spec coherence and file scope."""
        enforce_spec = self.config.require_spec if require_spec is None else require_spec
        if enforce_spec:
            spec_report = SpecMesh(self.repo_root).check()
            if not spec_report.passed:
                decision = ScopeDecision(
                    allowed=False,
                    code="SPEC_COHERENCE_FAILED",
                    target=path,
                    reason=(
                        f"SpecMesh Phase 0 gate failed with {spec_report.error_count} error(s); "
                        "fix SA specifications before editing code."
                    ),
                    stats={"spec_errors": spec_report.error_count},
                )
                self.replay.record(
                    tool="specmesh.check",
                    args={"path": path},
                    result=decision.to_dict(),
                    exit_code=2,
                )
                return decision

        decision = self.scope.check_file_write(path, added_lines=added_lines)
        self.replay.record(
            tool="scopegate.check_file_write",
            args={"path": path, "added_lines": added_lines},
            result=decision.to_dict(),
            exit_code=0 if decision.allowed else 2,
        )
        return decision

    def run_checked_command(
        self, command: list[str], command_kind: str | None = None
    ) -> dict[str, Any]:
        """Phase 1 + Phase 3: Check command with ScopeGate, execute, and record in GroundGate + ReplayGate."""
        cmd_str = " ".join(command)
        decision = self.scope.check_command(cmd_str)
        if not decision.allowed:
            self.replay.record(
                tool="scopegate.check_command",
                args={"command": cmd_str},
                result=decision.to_dict(),
                exit_code=2,
            )
            return {"allowed": False, "decision": decision.to_dict()}

        proc = subprocess.run(command, cwd=self.repo_root, text=True, capture_output=True)
        entry = self.ground.ledger.record_command(
            command=command,
            exit_code=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            command_kind=command_kind,
        )
        self.replay.record(
            tool=f"cmd:{entry.command_kind}",
            args={"command": cmd_str},
            result={"stdout": proc.stdout, "stderr": proc.stderr, "counts": entry.parsed_counts},
            exit_code=proc.returncode,
            tree_hash=entry.tree_hash,
        )
        return {
            "allowed": True,
            "exit_code": proc.returncode,
            "tree_hash": entry.tree_hash,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }

    def verify_emission(self, draft_markdown: str) -> CompileResult:
        """Phase 3 (GroundGate): Verify final Markdown draft and log outcome to ReplayGate."""
        result = self.ground.compile(draft_markdown)
        self.replay.record(
            tool="groundgate.compile",
            args={"draft_len": len(draft_markdown)},
            result=result.to_dict(),
            exit_code=0 if result.passed else 2,
            tree_hash=result.current_tree_hash,
            ground_passed=result.passed,
        )
        return result

    def report(self) -> ReliabilityReport:
        """Cross-cutting (ReplayGate): Return deterministic reliability scorecard."""
        return self.replay.score()
