"""Real, executable performance benchmarks for the parts of this project that
run without a live fabric: topology validation and AI-agent reasoning.

These are genuine measured numbers from this machine — not fabricated, not
representative of live-fabric performance (see benchmarks/live_fabric/ for
that — those require the real thing).
"""

from __future__ import annotations

import statistics
import sys
import timeit
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "automation"))
sys.path.insert(0, str(REPO_ROOT / "ai-agent"))

from fabricctl.topology import Topology  # noqa: E402
from fabricctl.validators import run_all  # noqa: E402
from agent.evidence import BgpEvidence  # noqa: E402
from reasoning.bgp import diagnose_bgp_idle  # noqa: E402

TOPOLOGY_PATH = REPO_ROOT / "topology" / "configs" / "fabric-topology.yaml"


def bench_topology_validation(iterations: int = 200) -> dict:
    topo = Topology.load(TOPOLOGY_PATH)  # load once; measure validation only
    times = timeit.repeat(lambda: run_all(topo), number=1, repeat=iterations)
    return {
        "iterations": iterations,
        "mean_ms": round(statistics.mean(times) * 1000, 4),
        "median_ms": round(statistics.median(times) * 1000, 4),
        "p95_ms": round(sorted(times)[int(iterations * 0.95)] * 1000, 4),
    }


def bench_topology_load_and_validate(iterations: int = 200) -> dict:
    def full_cycle():
        topo = Topology.load(TOPOLOGY_PATH)
        run_all(topo)

    times = timeit.repeat(full_cycle, number=1, repeat=iterations)
    return {
        "iterations": iterations,
        "mean_ms": round(statistics.mean(times) * 1000, 4),
        "median_ms": round(statistics.median(times) * 1000, 4),
        "p95_ms": round(sorted(times)[int(iterations * 0.95)] * 1000, 4),
    }


def bench_ai_agent_diagnosis(iterations: int = 200) -> dict:
    ev = BgpEvidence(
        neighbor_ip="10.0.0.2", bgp_state="Idle",
        local_interface="eth1", interface_status="up",
        neighbor_icmp_reachable=True, tcp_179_connect_success=False,
    )
    times = timeit.repeat(lambda: diagnose_bgp_idle(ev), number=1, repeat=iterations)
    return {
        "iterations": iterations,
        "mean_ms": round(statistics.mean(times) * 1000, 4),
        "median_ms": round(statistics.median(times) * 1000, 4),
        "p95_ms": round(sorted(times)[int(iterations * 0.95)] * 1000, 4),
    }


def run_all_benchmarks() -> dict:
    return {
        "topology_validation_only": bench_topology_validation(),
        "topology_load_and_validate": bench_topology_load_and_validate(),
        "ai_agent_bgp_diagnosis": bench_ai_agent_diagnosis(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_all_benchmarks(), indent=2))
