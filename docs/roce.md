# AI Workload Networking / RoCE Concepts

## Honesty boundary (read this first)

**No RDMA hardware, no real Spectrum ASIC, no real RoCEv2 transport is used anywhere in this
project.** `benchmarks/traffic_sim/` is a real, computed software simulation of the
*concepts* — ECMP flow distribution, PFC-style back-pressure vs. lossy drop behavior, ECN
marking thresholds — using textbook discrete-event queueing, not hardware measurement. See
the module docstrings in `queue_model.py` and `ecmp_model.py` for exactly what is and isn't
modeled.

## Why these concepts matter for AI/HPC fabrics

GPU collective communication (all-reduce, all-to-all) is bursty, high-fan-out, and highly
sensitive to tail latency — a single dropped/retransmitted flow can stall an entire
synchronous training step. This is why AI fabrics lean on:

- **ECMP** for east-west bandwidth, but ECMP hashing can *polarize* — concentrate flows
  unevenly onto a subset of paths purely due to hash collisions, not actual load
- **PFC (Priority Flow Control)** for lossless behavior — back-pressure instead of drops
- **ECN** as an earlier, less disruptive congestion signal before PFC pause kicks in

## Real, computed results from this project's simulation

Reproduce: `python3 -m benchmarks.traffic_sim.scenarios` from repo root.

```json
{
  "experiment_1_normal_traffic": {
    "flow_count": 20,
    "path_loads_bytes": {"0": 400000000, "1": 600000000},
    "imbalance_ratio": 1.2
  },
  "experiment_2_congestion_one_path (lossless/PFC)": {
    "max_occupancy_bytes": 90000000,
    "ecn_marked_steps": 20,
    "pfc_paused_steps": 18,
    "total_dropped_bytes": 0
  },
  "experiment_3_link_failure_ecmp_redistribution": {
    "imbalance_before": 1.2,
    "imbalance_after": 1.0,
    "max_single_path_load_before": 600000000,
    "max_single_path_load_after": 1000000000
  },
  "experiment_5_packet_loss_lossy_mode": {
    "max_occupancy_bytes": 140000000,
    "total_dropped_bytes": 660000000,
    "ecn_marked_steps": 20
  }
}
```

### What this actually demonstrates

- **Experiment 1** — with only 20 flows across 2 ECMP paths, the hash already shows a
  1.2x imbalance (400MB vs 600MB) purely from hash distribution, not real congestion — a
  real, small-scale illustration of ECMP polarization.
- **Experiments 2 vs. 5** — same sustained overload (100MB/step in, 60MB/step out), same
  thresholds, two different fabric behaviors: lossless mode absorbs it entirely via PFC
  pausing (**zero drops**, 18 of 20 steps paused), lossy mode drops **660MB total**. This is
  the computed, quantified case for why RoCE fabrics use PFC/lossless Ethernet instead of
  standard best-effort forwarding for AI/HPC traffic.
- **Experiment 3** — losing one of two ECMP paths (a link failure) doesn't just halve
  capacity — it also perfectly balances load (imbalance ratio drops to 1.0) because with only
  one path left, everything necessarily takes it, at roughly double the max single-path load.

### A real bug this simulation caught

An earlier version of `queue_model.py` allowed drops even in "lossless" mode, because the PFC
threshold check compared against a stale post-service occupancy value from the *previous*
step instead of the current one. Running the simulation surfaced the contradiction
immediately (drops shouldn't happen in a mode called "lossless"), and `tests/test_traffic_sim.py`
now has a regression test (`test_lossless_mode_never_drops_by_construction`) guarding against
it recurring. This is a real example of why this project runs and tests its simulations
instead of just describing them.

## What real hardware would add that this can't show

- Actual PFC pause-frame propagation timing across multiple hops
- Real vendor-specific ECMP hash function behavior (undocumented, ASIC-specific)
- Real buffer architecture (shared vs. per-port, dynamic thresholds)
- Actual RDMA verbs-level transport behavior and real NIC offload performance
