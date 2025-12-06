#!/usr/bin/env bash
set -e

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "Launching backend and frontend..."

cd "$ROOT_DIR"
./backend.sh &
BACKEND_PID=$!

./frontend.sh &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID" INT TERM
wait
