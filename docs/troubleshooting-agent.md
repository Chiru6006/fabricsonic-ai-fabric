# AI Troubleshooting Agent

## Design decision: rules engine over structured evidence, not a free-form LLM call

The project spec is explicit: *"Do not allow the AI component to invent network facts."*
A general-purpose LLM given a BGP problem description will readily generate plausible-sounding
but unverified root causes. To guarantee it can't, the core reasoning engine
(`reasoning/bgp.py`) is a deterministic function over a structured `BgpEvidence` object —
every field is `Optional`, and `None` means **UNKNOWN**, never a negative signal.

Every claim the agent makes is labeled:

- **OBSERVED** — present directly in the input evidence
- **INFERRED** — derived by a rule from one or more OBSERVED fields, with the inference
  spelled out (e.g. "ICMP-reachable but TCP/179 fails → filtering, not an L3 issue")
- **UNKNOWN** — never assumed; listed explicitly so the operator knows what to collect next

## Example (real, executed output — not hand-written)

Input evidence: interface up, neighbor ICMP-reachable, TCP/179 connect failed, BGP state Idle.

```
BGP neighbor 10.0.0.2 is Idle.

Root cause candidates (ranked):
  1. [HIGH] TCP/179 connectivity failure (filtering or remote BGP process down)
       [OBSERVED] TCP/179 connection failed
       [INFERRED] neighbor is ICMP-reachable but TCP/179 still fails — points at ACL/firewall
       filtering or the remote BGP process, not an L3 path issue
  2. [LOW] Local interface down
       [OBSERVED] interface eth1 is up

UNKNOWN (not supplied, not assumed): route-to-neighbor presence, ASN config match, auth
configuration match

Recommended next diagnostic: Check TCP/179 filtering (ACLs/firewall) on the path and confirm
the remote BGP process is running.
```

Reproduce: `cd ai-agent && python3 demo.py`

## What's real vs. what needs a live fabric

| Piece | Status |
|---|---|
| Reasoning engine (`reasoning/bgp.py`) | EXECUTED — pure Python, fully unit tested, no fabric required |
| Evidence schema (`agent/evidence.py`) | EXECUTED |
| Demo evidence in `demo.py` | Hand-written fixture, clearly labeled — not live-collected |
| Live collectors (`collectors/`) | Phase 5+ — requires a running fabric to poll `show bgp summary`, interface counters, syslog, and populate `BgpEvidence` from real state |

## Why this scales beyond BGP

`BgpEvidence` / `diagnose_bgp_idle` is the first of what should become a family of
evidence→diagnosis functions (interface flap, VXLAN VTEP unreachable, high packet loss, etc.),
all following the same OBSERVED/INFERRED/UNKNOWN discipline. The pattern, not just the BGP
case, is the reusable part.

## Trade-offs considered

- **LLM-generated explanations, rules-based facts (rejected for now, noted as a future
  extension):** an LLM could take the *already-determined* OBSERVED/INFERRED evidence and
  phrase it more naturally for a human reader, without being allowed to introduce new claims.
  Not built in this pass to keep the tested surface area small and fully deterministic —
  a good Phase 7+ extension once the evidence-collection side is live.
