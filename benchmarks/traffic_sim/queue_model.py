"""Discrete-time queue occupancy model for congestion/PFC/ECN behavior.

HONESTY NOTE: this is a simplified, textbook-level discrete-time queueing
simulation (arrival rate vs. service rate over fixed time steps), used to
illustrate the *concepts* of ECN marking thresholds and PFC pause behavior
under sustained congestion. It does NOT model real switch ASIC buffer
architecture, real PFC pause-frame timing, or real hardware queue depths —
those require the physical Spectrum ASIC named in the original project
brief, which this project explicitly does not have access to. Numbers
produced are internally consistent (computed, not fabricated) but are
illustrative of the pattern, not predictive of real hardware behavior.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class QueueStepResult:
    step: int
    occupancy_bytes: int
    ecn_marked: bool
    pfc_paused: bool
    dropped_bytes: int


@dataclass
class QueueSimResult:
    steps: list[QueueStepResult] = field(default_factory=list)

    @property
    def max_occupancy_bytes(self) -> int:
        return max((s.occupancy_bytes for s in self.steps), default=0)

    @property
    def total_dropped_bytes(self) -> int:
        return sum(s.dropped_bytes for s in self.steps)

    @property
    def ecn_marked_steps(self) -> int:
        return sum(1 for s in self.steps if s.ecn_marked)

    @property
    def pfc_paused_steps(self) -> int:
        return sum(1 for s in self.steps if s.pfc_paused)


def simulate_queue(
    arrival_bytes_per_step: list[int],
    service_bytes_per_step: int,
    queue_capacity_bytes: int,
    ecn_threshold_bytes: int,
    pfc_threshold_bytes: int,
    lossless: bool = True,
) -> QueueSimResult:
    """Step through a simple arrival/service queue model.

    - Below ecn_threshold: no marking.
    - At/above ecn_threshold, below pfc_threshold: ECN-mark egress traffic
      (congestion signal, no loss/pause) — models a lossless-fabric-style
      early-warning mechanism.
    - lossless=True: the queue is never allowed to grow past
      pfc_threshold_bytes — arrivals beyond that are treated as throttled
      at the sender (PFC pause), not queued and not dropped. This is the
      defining behavioral difference of a lossless fabric: back-pressure
      instead of loss.
    - lossless=False: arrivals are always admitted; if resulting occupancy
      exceeds queue_capacity_bytes, the excess is dropped.
    """
    if ecn_threshold_bytes > pfc_threshold_bytes:
        raise ValueError("ecn_threshold_bytes must be <= pfc_threshold_bytes")
    if pfc_threshold_bytes > queue_capacity_bytes:
        raise ValueError("pfc_threshold_bytes must be <= queue_capacity_bytes")

    occupancy = 0
    result = QueueSimResult()

    for step, arrival in enumerate(arrival_bytes_per_step):
        dropped = 0
        pfc_paused = False

        if lossless:
            admittable = max(0, pfc_threshold_bytes - occupancy)
            admitted = min(arrival, admittable)
            if admitted < arrival:
                pfc_paused = True
        else:
            admitted = arrival

        occupancy += admitted

        if not lossless and occupancy > queue_capacity_bytes:
            dropped = occupancy - queue_capacity_bytes
            occupancy = queue_capacity_bytes

        ecn_marked = occupancy >= ecn_threshold_bytes

        occupancy = max(0, occupancy - service_bytes_per_step)

        result.steps.append(QueueStepResult(
            step=step, occupancy_bytes=occupancy, ecn_marked=ecn_marked,
            pfc_paused=pfc_paused, dropped_bytes=dropped,
        ))

    return result
