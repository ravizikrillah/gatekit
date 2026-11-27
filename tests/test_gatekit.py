"""End-to-end integration tests for GateKit orchestrating ScopeGate, GroundGate, and ReplayGate."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from gatekit.cli import main as cli_main


def _init_git(tmp_path: Path) -> Path:
    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "T"], cwd=tmp_path, check=True)
    return tmp_path


def test_gatekit_full_triad_end_to_end(tmp_path: Path, capsys) -> None:
    repo = _init_git(tmp_path)
    (repo / ".gitignore").write_text(".gatekit/\n.groundgate/\n.replaygate/\n.scopegate/\n", encoding="utf-8")
    src = repo / "src"
    src.mkdir()
    app = src / "app.py"
    app.write_text("def hello():\n    return 'world'\n", encoding="utf-8")

    assert cli_main(["init", "--repo", str(repo), "--allow", "src/**", "--protect", "tests/**"]) == 0
    assert cli_main(["preflight", "--repo", str(repo), "--path", "src/app.py"]) == 0
    assert cli_main(["preflight", "--repo", str(repo), "--path", "tests/test_app.py"]) == 2
    assert cli_main(["run", "--repo", str(repo), "--", "git", "push"]) == 2
    assert (
        cli_main(
            [
                "run",
                "--repo",
                str(repo),
                "--kind",
                "test",
                "--",
                "python3",
                "-c",
                "print('3 passed in 0.01s')",
            ]
        )
        == 0
    )

    draft = repo / ".gatekit" / "draft.md"
    draft.write_text(
        "Updated `hello` in [app.py](src/app.py#L1-L2).\n3/3 tests passed.",
        encoding="utf-8",
    )
    capsys.readouterr()

    assert cli_main(["verify", "--repo", str(repo), "--draft", str(draft), "--json"]) == 0
    verify_out = json.loads(capsys.readouterr().out)
    assert verify_out["passed"] is True

    assert cli_main(["report", "--repo", str(repo)]) == 0
    rep = json.loads(capsys.readouterr().out)
    assert rep["ground_checks"] == 1
    assert rep["ground_passes"] == 1


def test_gatekit_phase0_require_spec_blocks_on_drift(tmp_path: Path, capsys) -> None:
    repo = _init_git(tmp_path)
    (repo / ".gitignore").write_text(".gatekit/\n.groundgate/\n.replaygate/\n.scopegate/\n.specmesh/\n", encoding="utf-8")
    (repo / "flows").mkdir()
    (repo / "contracts").mkdir()
    (repo / "flows" / "flow.puml").write_text("@startuml\nA -> B : POST /v1/missing\n@enduml\n", encoding="utf-8")
    (repo / "contracts" / "ifa.md").write_text("## POST /v1/existing\n", encoding="utf-8")

    assert cli_main(["init", "--repo", str(repo), "--allow", "src/**", "--require-spec"]) == 0
    capsys.readouterr()

    # Blocked at Phase 0 because SpecMesh finds RULE-SEQ-01 error
    assert cli_main(["preflight", "--repo", str(repo), "--path", "src/app.py"]) == 2
    out = json.loads(capsys.readouterr().out)
    assert out["code"] == "SPEC_COHERENCE_FAILED"

    # Fix spec -> preflight passes
    (repo / "contracts" / "ifa.md").write_text("## POST /v1/missing\n", encoding="utf-8")
    assert cli_main(["preflight", "--repo", str(repo), "--path", "src/app.py"]) == 0
