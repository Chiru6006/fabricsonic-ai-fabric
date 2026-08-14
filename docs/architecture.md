# Architecture

## Topology
![FabricSONiC leaf-spine topology](../topology/diagrams/fabric-topology.svg)

```
                     SPINE-01        SPINE-02
                    /   |    \      /   |    \
                LEAF-01     LEAF-02     LEAF-03
               /   |   \   /   |   \   /   |   \
            GPU1 GPU2 STG1 GPU3 GPU4 STG2 GPU5 MGMT1
```

- 2 spine nodes, 3 leaf nodes, 5 GPU-role hosts, 2 storage-role hosts, 1 mgmt host
- Full BGP mesh: leaf↔spine, unnumbered where SONiC-VS/FRR support allows, else point-to-point /31s with loopback-sourced sessions
- ECMP across dual spines for all leaf-to-leaf east-west paths
- VXLAN/EVPN overlay for tenant segmentation between GPU/storage segments; anycast gateway at each leaf

## Why leaf-spine (design decision)

Leaf-spine gives predictable, non-blocking east-west bandwidth via ECMP — the traffic pattern AI/HPC workloads actually generate (GPU-to-GPU all-reduce, not client-server north-south). A 3-tier or single-core design was considered and rejected: it reintroduces a bottleneck exactly where AI collective communication needs the most bandwidth.

## SONiC / SAI Pipeline
![SONiC/SAI configuration pipeline](../topology/diagrams/sonic-sai-pipeline.svg)
```
Application / Network Configuration
        ↓
   SONiC CLI / config_db.json
        ↓
      SWSS  (orchagent, portsyncd, etc.)
        ↓
   Redis databases (CONFIG_DB → APPL_DB → ASIC_DB, with COUNTERS_DB / STATE_DB fed back up)
        ↓
     syncd
        ↓
      SAI   (Switch Abstraction Interface — vendor-neutral C API)
        ↓
SAI implementation (SAI-VS virtual backend in this project; a vendor ASIC SDK, e.g. Spectrum, in production)
        ↓
  Forwarding behavior
```

Phase 3 (`docs/sai-architecture.md`) walks a single config change (e.g. adding a VLAN) through every one of these layers with actual `redis-cli` output from a running SONiC-VS instance.

### Redis databases used

- **CONFIG_DB** — intended configuration (what you asked for)
- **APPL_DB** — normalized application-level state consumed by orchagent
- **ASIC_DB** — the literal SAI object model as it exists on the (virtual) ASIC
- **COUNTERS_DB** — polled hardware/virtual counters
- **STATE_DB** — operational/runtime state (link up/down, BGP session state mirrored from FRR, etc.)

## Fabric Layers Summary

| Layer | Real tech | What's EXECUTED vs DECLARATIVE |
|---|---|---|
| Underlay routing | FRR (BGP, BFD) | DECLARATIVE — configs are correct/complete, brought up on your machine via containerlab |
| Overlay | VXLAN/EVPN | DECLARATIVE |
| SAI object layer | SAI-VS | DECLARATIVE (bring-up), EXECUTED once the C++ harness runs against a live SAI-VS instance |
| Automation | fabricctl (Python) | EXECUTED — unit-testable logic runs in any Python 3.10+ environment, no fabric needed |
| AI agent | Python + evidence collectors | EXECUTED against sample/collected evidence; live collection needs a running fabric |
| Telemetry | Prometheus/Grafana | DECLARATIVE — compose stack, requires Docker |

## Failure Modes Considered

- **Spine failure** — ECMP over the remaining spine should re-converge without leaf reconfiguration; measured in Phase 10
- **BGP session flap** — BFD (where supported by SONiC-VS/FRR) should detect faster than default BGP timers; both paths documented
- **VXLAN VTEP unreachable** — overlay traffic black-holes until underlay reconverges; this is why underlay convergence time is a primary benchmark, not overlay convergence

## Scalability Implications

This topology (2 spine / 3 leaf) is intentionally small for a laptop-class dev environment. The automation and AI-agent layers are written topology-size-agnostic (they read the topology YAML, not hardcoded node counts), so the same code targets a much larger fabric without modification — only the containerlab resource footprint changes.
