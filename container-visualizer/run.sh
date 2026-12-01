#!/bin/bash

set -Eeuo pipefail

BASE="$(cd "$(dirname "$0")" && pwd)"

container run --rm \
    -v "$BASE/main.sh:/work/main.sh" \
    -v "$BASE/fireworks.py:/work/fireworks.py" \
    -v "$BASE/input:/work/input" \
    -v "$BASE/output:/work/output" \
    -v "$BASE/waveform.py:/work/waveform.py" \
    audio-visualizer:latest \
    "$@"