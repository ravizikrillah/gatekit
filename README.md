# GateKit

**Unified Deterministic AI Agent Triad Orchestrator ([SpecMesh](https://github.com/ravizikrillah/specmesh) + [ScopeGate](https://github.com/ravizikrillah/scopegate) + [SagaGate](https://github.com/ravizikrillah/sagagate) + [GroundGate](https://github.com/ravizikrillah/groundgate) + [ReplayGate](https://github.com/ravizikrillah/replaygate)).**

`GateKit` wires all lifecycle gates and deterministic replay into one CLI and Python orchestrator:

```text
[0. SpecMesh]   ──► Pre-development SA specification coherence gate (--require-spec)
       │
[1. ScopeGate]  ──► Enforce allowed paths, test integrity lock & blast radius
       │
[2. SagaGate]   ──► Transactional MCP dry-run, Shadow Ledger & Outbox staging
       │
[3. GroundGate] ──► Pre-emission Markdown claim & git write-tree compiler
       │
[4. ReplayGate] ──► Deterministic JSONL cassette & reliability scorecard
```

## Installation

### Zero-Install with `uvx` (Recommended)

```bash
uvx --from git+https://github.com/ravizikrillah/gatekit.git gatekit --help
```

### Local Clone

```bash
cd gatekit
uv venv
uv pip install -e ".[dev]"
uv run pytest -v
```

## Quickstart

```bash
uv run gatekit init --repo . --allow "src/**" --protect "tests/**"
uv run gatekit preflight --repo . --path src/app.py
uv run gatekit run --repo . --kind test -- pytest -q
uv run gatekit verify --repo . --draft - --json < response.md
uv run gatekit report --repo .
```

## Installing the Agent Skill

```bash
npx skills add ravizikrillah/gatekit
```

Or locally:

```bash
chmod +x install-skill.sh
./install-skill.sh
```

## License

MIT
