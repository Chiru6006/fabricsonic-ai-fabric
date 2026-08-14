#!/usr/bin/env bash
# BGP convergence time benchmark — run on a live fabric (see docs/bringup.md).
# Measures wall-clock time from a link-down fault injection to BGP reconvergence.
#
# Usage: ./convergence_time.sh <device> <interface>
# Example: ./convergence_time.sh leaf01 eth2

set -euo pipefail
DEVICE="${1:?device name required}"
IFACE="${2:?interface required}"
CONTAINER="clab-fabricsonic-${DEVICE}"

echo "Capturing pre-fault BGP state..."
docker exec "$CONTAINER" vtysh -c "show bgp summary"

START=$(date +%s.%N)
echo "Injecting link-down fault on $IFACE..."
docker exec "$CONTAINER" ip link set dev "$IFACE" down

echo "Polling for reconvergence (checking every 0.5s, 60s timeout)..."
for _ in $(seq 1 120); do
  if docker exec "$CONTAINER" vtysh -c "show bgp summary" | grep -q "Establ"; then
    END=$(date +%s.%N)
    echo "Reconverged."
    break
  fi
  sleep 0.5
done

python3 -c "print(f'Convergence time: {${END:-0} - ${START}:.2f}s')" || \
  echo "Reconvergence not detected within timeout — check session state manually."

echo "Recovering: bringing $IFACE back up..."
docker exec "$CONTAINER" ip link set dev "$IFACE" up
