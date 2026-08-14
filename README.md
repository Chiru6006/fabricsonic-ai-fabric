# FabricSONiC — AI-Aware SONiC/SAI Data Center Fabric

A production-inspired, virtualized AI data center Ethernet fabric built on **SONiC** and **SAI**, with a Python automation CLI, an evidence-grounded AI troubleshooting agent, real-time telemetry, and a fault-injection/benchmarking framework.

## Problem Statement

AI data center fabrics (leaf-spine, BGP/ECMP underlay, VXLAN/EVPN overlay) are complex distributed systems where a single misconfiguration or link failure can silently degrade GPU-cluster throughput. Operators need fabrics that are **automatable, observable, and diagnosable** — not just configurable. This project builds and instruments such a fabric end-to-end, using the same open-source NOS (SONiC) and switch abstraction layer (SAI) used in real AI factory deployments.

## Honesty / Scope Boundary

This project draws a hard, explicit line between three categories, called out throughout the docs and code:

| Label | Meaning |
|---|---|
| **EXECUTED** | Actually run and verified — real BGP sessions, real SAI-VS object calls, real test output, real measured timings |
| **DECLARATIVE / RUN-ON-YOUR-MACHINE** | Real, correct configuration (containerlab topology, SONiC configs) that requires Docker/KVM to bring up — not runnable inside a sandboxed dev container |
| **SIMULATED** | Explicitly modeled behavior (e.g., RoCE-style congestion via `tc netem`, synthetic GPU traffic patterns) standing in for real ASIC/RDMA hardware, never presented as hardware-measured |

No physical NVIDIA Spectrum ASIC hardware is used or claimed. No fabricated logs, benchmark numbers, or production deployment claims appear anywhere in this repo.

## Architecture
![FabricSONiC leaf-spine topology](topology/diagrams/fabric-topology.svg)

See [`docs/architecture.md`](docs/architecture.md), [`docs/sonic-architecture.md`](docs/sonic-architecture.md), and [`docs/sai-architecture.md`](docs/sai-architecture.md).

## Repository Layout

```
docs/            architecture & design docs
topology/        containerlab topology defs, SONiC configs, diagrams
sonic/           SONiC config templates & scripts
sai/             SAI C/C++ test harness
automation/      fabricctl CLI + validators
ai-agent/        evidence-based troubleshooting agent
telemetry/       Prometheus/Grafana stack
fault-injection/ fault injection framework
benchmarks/      performance test scripts + results
tests/           top-level test suite
```

## Status

🚧 Under active development. See [`docs/PROGRESS.md`](docs/PROGRESS.md) for phase-by-phase status.

## Quick Start (once Phase 2+ lands)

```bash
# On a machine with Docker + containerlab:
cd topology/containerlab
containerlab deploy -t fabric.clab.yml

# Automation CLI (runs anywhere with Python 3.10+):
pip install -e automation/
fabricctl validate --topology topology/configs/fabric-topology.yaml
```

## License

MIT (see `LICENSE`)
