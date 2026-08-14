# SONiC-VS Bring-Up Guide

Run this on a machine with Docker + KVM/nested virtualization (this project's dev sandbox
has neither — see repo root README). Tested command sequence based on upstream
sonic-buildimage / containerlab documentation; you are the one actually running these,
so treat this as a precise checklist, not a guarantee — versions drift.

## 1. Prerequisites

```bash
# Docker
sudo apt-get update && sudo apt-get install -y docker.io
sudo usermod -aG docker $USER   # log out/in after this

# KVM check (should print at least one line if virtualization is available)
egrep -c '(vmx|svm)' /proc/cpuinfo

# containerlab
bash -c "$(curl -sL https://get.containerlab.dev)"
```

## 2. Get the SONiC-VS image

Building from source is the most reliable path (pre-built images move around):

```bash
git clone --recursive https://github.com/sonic-net/sonic-buildimage.git
cd sonic-buildimage
make init
make configure PLATFORM=vs
make target/docker-sonic-vs.gz
docker load < target/docker-sonic-vs.gz
docker tag docker-sonic-vs:latest docker-sonic-vs:latest
```

This step is resource-heavy (expect it to take a while and use significant disk space).
If upstream publishes a pre-built `docker-sonic-vs` image at the time you do this, pulling
it directly is faster — check the sonic-buildimage README for current instructions.

## 3. Deploy the topology

```bash
cd fabricsonic-ai-fabric/topology/containerlab
sudo containerlab deploy -t fabric.clab.yml
```

`sudo` is typically required for containerlab's network namespace manipulation.

## 4. Push generated configs

```bash
# From repo root — regenerate FRR configs from the topology model
python3 sonic/scripts/generate_frr_config.py

# Copy each node's config in (adjust container names to what containerlab assigned)
docker cp sonic/configs/generated/leaf01.frr.conf clab-fabricsonic-leaf01:/etc/frr/bgpd.conf
docker exec clab-fabricsonic-leaf01 vtysh -c "copy running-config startup-config"
# ...repeat per node
```

## 5. Verify BGP came up

```bash
docker exec clab-fabricsonic-leaf01 vtysh -c "show bgp summary"
```

Expect to see both spine neighbors in `Established` state. If a session sits in `Idle` or
`Active`, that's exactly the scenario `ai-agent/demo.py` is built to help triage — feed the
real `show bgp summary` / interface / reachability output into a `BgpEvidence` object and
run `diagnose_bgp_idle()` against it.

## 6. Verify VXLAN/EVPN

```bash
docker exec clab-fabricsonic-leaf01 vtysh -c "show evpn vni"
docker exec clab-fabricsonic-leaf01 bridge fdb show
```

## 7. Bring up telemetry

```bash
cd telemetry
docker compose up -d
```

## 8. Tear down

```bash
cd topology/containerlab
sudo containerlab destroy -t fabric.clab.yml
```

## Known friction points

- containerlab's `sonic-vs` kind support and image tagging conventions change between
  releases — check `containerlab inspect --all` if a node doesn't come up as expected.
- SONiC-VS's FRR integration path (`/etc/frr/` vs. SONiC's own `config_db.json`-driven BGP
  config) varies by SONiC release; if `vtysh` config doesn't stick, check whether that
  build expects `config_db.json` BGP stanzas instead — SONiC's `bgpcfgd` can override
  manually-pushed FRR config on some builds.
- Nested virtualization inside a cloud VM (if that's your Docker host) needs the *outer*
  hypervisor to expose `vmx`/`svm` to the VM — not all cloud providers allow this by default.
