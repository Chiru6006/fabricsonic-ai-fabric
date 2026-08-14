# Performance & Benchmarks

## Software benchmarks (real, measured on this dev machine)

Reproduce: `python3 benchmarks/software_benchmarks.py` from repo root.

```json
{
  "topology_validation_only": {
    "iterations": 200, "mean_ms": 0.1042, "median_ms": 0.0972, "p95_ms": 0.1419
  },
  "topology_load_and_validate": {
    "iterations": 200, "mean_ms": 3.8666, "median_ms": 3.8257, "p95_ms": 4.1646
  },
  "ai_agent_bgp_diagnosis": {
    "iterations": 200, "mean_ms": 0.0035, "median_ms": 0.003, "p95_ms": 0.0048
  }
}
```

**What these numbers mean and don't mean:** they measure this project's own automation
code (topology validation, AI-agent reasoning) running on this dev machine's CPU — real,
reproducible, but not a claim about any specific production hardware. They're useful for
one thing in particular: showing that `fabricctl validate` and the AI agent are fast enough
to run as a pre-commit or CI gate without meaningfully slowing anyone down (sub-millisecond
to low-single-digit-millisecond).

**Where nearly all the wall-clock time actually goes:** loading and parsing the YAML file
(~3.8ms) dwarfs the validation logic itself (~0.1ms) — parsing, not checking, is the
bottleneck at this scale. That gap would matter for a much larger topology (hundreds of
nodes); at 5 nodes it's not something worth optimizing yet.

## Live-fabric benchmarks (declarative — need Docker/KVM, see docs/bringup.md)

`benchmarks/live_fabric/convergence_time.sh` — measures wall-clock BGP reconvergence time
after a link-down fault injection (uses `fabricctl fault-inject` command shapes from
`fault-injection/planner.py`).

`benchmarks/live_fabric/throughput.sh` — iperf3-based throughput between two GPU-role hosts.

Neither has been run — no live fabric exists in this dev sandbox. Numbers from these scripts
will be added here once you run them per docs/bringup.md, with real captured output, same as
everything else in this repo.

## AI/RoCE traffic simulation results

See `docs/roce.md` for the full writeup — includes a real bug the simulation caught and a
regression test added because of it.
