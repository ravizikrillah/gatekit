---
name: gatekit
description: Use GateKit as the unified orchestrator for the AI agent safety triad—enforcing ScopeGate preflight checks, SagaGate transactional tool safety, GroundGate pre-emission verification, and ReplayGate reliability scoring.
---

# GateKit Agent Workflow

Use `gatekit` when you want a single entrypoint covering all phases of deterministic agent execution:

1. **Initialize Triad**: `gatekit init --repo . --allow "src/**" --protect "tests/**"`
2. **Phase 1 Preflight (`ScopeGate`)**: `gatekit preflight --repo . --path <file>`
3. **Run & Record Commands**: `gatekit run --repo . --kind test -- <command>`
4. **Phase 3 Verify (`GroundGate`)**: `gatekit verify --repo . --draft - --json`
5. **Reliability Scorecard (`ReplayGate`)**: `gatekit report --repo .`
