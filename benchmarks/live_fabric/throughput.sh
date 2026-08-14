#!/usr/bin/env bash
# Throughput benchmark between two GPU-role hosts — run on a live fabric.
# Usage: ./throughput.sh <server-host> <client-host>
# Example: ./throughput.sh gpu1 gpu3

set -euo pipefail
SERVER="${1:?server host required}"
CLIENT="${2:?client host required}"
SERVER_CONTAINER="clab-fabricsonic-${SERVER}"
CLIENT_CONTAINER="clab-fabricsonic-${CLIENT}"

SERVER_IP=$(docker exec "$SERVER_CONTAINER" hostname -i)

echo "Starting iperf3 server on $SERVER ($SERVER_IP)..."
docker exec -d "$SERVER_CONTAINER" iperf3 -s

sleep 1

echo "Running iperf3 client from $CLIENT to $SERVER for 10s..."
docker exec "$CLIENT_CONTAINER" iperf3 -c "$SERVER_IP" -t 10 -J > "throughput_${CLIENT}_to_${SERVER}.json"

echo "Result saved to throughput_${CLIENT}_to_${SERVER}.json"
python3 -c "
import json
with open('throughput_${CLIENT}_to_${SERVER}.json') as f:
    data = json.load(f)
bps = data['end']['sum_received']['bits_per_second']
print(f'Measured throughput: {bps / 1e9:.2f} Gbps')
"

docker exec "$SERVER_CONTAINER" pkill iperf3 || true
