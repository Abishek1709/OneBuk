#!/bin/bash
set -e

FRONTEND_DIR="/home/pi/onebuk/frontend"
BACKEND_STATIC_DIR="/home/pi/onebuk/backend/static"

cd "$FRONTEND_DIR"
npm run build

# Copy built files to backend static dir so FastAPI can serve them
mkdir -p "$BACKEND_STATIC_DIR"
cp -r dist/* "$BACKEND_STATIC_DIR/"
echo "Frontend built and copied to backend/static/"
