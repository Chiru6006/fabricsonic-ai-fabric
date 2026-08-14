"""Scenario runner implementing the AI/RoCE experiments from the project spec.

Each scenario computes real numbers from the models in ecmp_model.py and
queue_model.py — nothing here is a hardcoded/fabricated result. See module
docstrings in those files for exactly what is and isn't modeled.
"""

from __future__ import annotations

from .ecmp_model import gpu_allreduce_flows, distribute_flows, imbalance_ratio
from .queue_model import simulate_queue

GPU_NODES = ["gpu1", "gpu2", "gpu3", "gpu4", "gpu5"]
NUM_SPINE_PATHS = 2


def experiment_1_normal_traffic() -> dict:
    """Normal AI workload traffic: all-reduce pattern across GPUs, ECMP-distributed."""
    flows = gpu_allreduce_flows(GPU_NODES, flow_size_bytes=50_000_000)  # 50MB per flow
    loads = distribute_flows(flows, NUM_SPINE_PATHS)
    return {
        "flow_count": len(flows),
        "path_loads_bytes": loads,
        "imbalance_ratio": round(imbalance_ratio(loads), 3),
    }


def experiment_2_congestion_one_path() -> dict:
    """Congestion introduced on one leaf-spine path: sustained arrival > service rate."""
    # 100MB/step arriving, 60MB/step serviced -> sustained overload
    arrivals = [100_000_000] * 20
    result = simulate_queue(
        arrival_bytes_per_step=arrivals,
        service_bytes_per_step=60_000_000,
        queue_capacity_bytes=200_000_000,
        ecn_threshold_bytes=80_000_000,
        pfc_threshold_bytes=150_000_000,
        lossless=True,
    )
    return {
        "max_occupancy_bytes": result.max_occupancy_bytes,
        "ecn_marked_steps": result.ecn_marked_steps,
        "pfc_paused_steps": result.pfc_paused_steps,
        "total_dropped_bytes": result.total_dropped_bytes,
    }


def experiment_3_link_failure_ecmp_redistribution() -> dict:
    """Link failure: same flows, one fewer ECMP path available."""
    flows = gpu_allreduce_flows(GPU_NODES, flow_size_bytes=50_000_000)
    loads_before = distribute_flows(flows, NUM_SPINE_PATHS)
    loads_after = distribute_flows(flows, NUM_SPINE_PATHS - 1)  # one spine path lost
    return {
        "imbalance_before": round(imbalance_ratio(loads_before), 3),
        "imbalance_after": round(imbalance_ratio(loads_after), 3),
        "max_single_path_load_before": max(loads_before.values()),
        "max_single_path_load_after": max(loads_after.values()),
    }


def experiment_5_packet_loss_lossy_mode() -> dict:
    """Same sustained overload as experiment 2, but in lossy (non-PFC) mode."""
    arrivals = [100_000_000] * 20
    result = simulate_queue(
        arrival_bytes_per_step=arrivals,
        service_bytes_per_step=60_000_000,
        queue_capacity_bytes=200_000_000,
        ecn_threshold_bytes=80_000_000,
        pfc_threshold_bytes=150_000_000,
        lossless=False,
    )
    return {
        "max_occupancy_bytes": result.max_occupancy_bytes,
        "total_dropped_bytes": result.total_dropped_bytes,
        "ecn_marked_steps": result.ecn_marked_steps,
    }


def experiment_6_high_utilization_no_congestion() -> dict:
    """High but sustainable utilization: arrival close to but under service rate."""
    arrivals = [55_000_000] * 20
    result = simulate_queue(
        arrival_bytes_per_step=arrivals,
        service_bytes_per_step=60_000_000,
        queue_capacity_bytes=200_000_000,
        ecn_threshold_bytes=80_000_000,
        pfc_threshold_bytes=150_000_000,
        lossless=True,
    )
    return {
        "max_occupancy_bytes": result.max_occupancy_bytes,
        "total_dropped_bytes": result.total_dropped_bytes,
        "pfc_paused_steps": result.pfc_paused_steps,
    }


def run_all() -> dict:
    return {
        "experiment_1_normal_traffic": experiment_1_normal_traffic(),
        "experiment_2_congestion_one_path": experiment_2_congestion_one_path(),
        "experiment_3_link_failure_ecmp_redistribution": experiment_3_link_failure_ecmp_redistribution(),
        "experiment_5_packet_loss_lossy_mode": experiment_5_packet_loss_lossy_mode(),
        "experiment_6_high_utilization_no_congestion": experiment_6_high_utilization_no_congestion(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_all(), indent=2))
