import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.traffic_sim.ecmp_model import Flow, ecmp_hash, distribute_flows, imbalance_ratio, gpu_allreduce_flows
from benchmarks.traffic_sim.queue_model import simulate_queue


def test_ecmp_hash_is_deterministic():
    f = Flow("gpu1", "gpu2", 50000, 50001, 1000)
    assert ecmp_hash(f, 4) == ecmp_hash(f, 4)


def test_ecmp_hash_within_range():
    f = Flow("gpu1", "gpu2", 50000, 50001, 1000)
    for n in (1, 2, 4, 8):
        assert 0 <= ecmp_hash(f, n) < n


def test_distribute_flows_conserves_total_bytes():
    flows = gpu_allreduce_flows(["gpu1", "gpu2", "gpu3"], flow_size_bytes=1000)
    loads = distribute_flows(flows, 2)
    assert sum(loads.values()) == len(flows) * 1000


def test_imbalance_ratio_perfectly_balanced_is_one():
    assert imbalance_ratio({0: 100, 1: 100}) == 1.0


def test_imbalance_ratio_skewed_is_above_one():
    assert imbalance_ratio({0: 100, 1: 300}) > 1.0


def test_gpu_allreduce_flows_excludes_self_pairs():
    flows = gpu_allreduce_flows(["gpu1", "gpu2"], flow_size_bytes=1000)
    assert all(f.src != f.dst for f in flows)
    assert len(flows) == 2  # gpu1->gpu2, gpu2->gpu1


# --- queue_model ---

def test_lossless_mode_never_drops_by_construction():
    """Regression test: an earlier version of this model allowed drops even
    in lossless mode because the PFC check compared against a stale
    post-service occupancy value. Lossless must never drop."""
    arrivals = [100_000_000] * 30  # sustained overload: 100M/step in, 60M/step out
    result = simulate_queue(
        arrival_bytes_per_step=arrivals,
        service_bytes_per_step=60_000_000,
        queue_capacity_bytes=200_000_000,
        ecn_threshold_bytes=80_000_000,
        pfc_threshold_bytes=150_000_000,
        lossless=True,
    )
    assert result.total_dropped_bytes == 0
    assert result.pfc_paused_steps > 0, "sustained overload should trigger PFC pause at some point"


def test_lossy_mode_drops_under_sustained_overload():
    arrivals = [100_000_000] * 30
    result = simulate_queue(
        arrival_bytes_per_step=arrivals,
        service_bytes_per_step=60_000_000,
        queue_capacity_bytes=200_000_000,
        ecn_threshold_bytes=80_000_000,
        pfc_threshold_bytes=150_000_000,
        lossless=False,
    )
    assert result.total_dropped_bytes > 0


def test_light_load_causes_no_congestion_signals():
    arrivals = [10_000_000] * 20  # well under service rate
    result = simulate_queue(
        arrival_bytes_per_step=arrivals,
        service_bytes_per_step=60_000_000,
        queue_capacity_bytes=200_000_000,
        ecn_threshold_bytes=80_000_000,
        pfc_threshold_bytes=150_000_000,
        lossless=True,
    )
    assert result.total_dropped_bytes == 0
    assert result.pfc_paused_steps == 0
    assert result.ecn_marked_steps == 0


def test_rejects_invalid_threshold_ordering():
    import pytest
    with pytest.raises(ValueError):
        simulate_queue([1000], 1000, 10_000, ecn_threshold_bytes=9000, pfc_threshold_bytes=8000)
    with pytest.raises(ValueError):
        simulate_queue([1000], 1000, 10_000, ecn_threshold_bytes=1000, pfc_threshold_bytes=20_000)
