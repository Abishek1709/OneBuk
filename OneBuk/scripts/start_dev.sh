#!/bin/bash
# Development mode: runs both servers with hot reload

ONEBUK_DIR="/home/pi/onebuk"

# Start backend in background
cd "$ONEBUK_DIR/backend"
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# Start frontend dev server
cd "$ONEBUK_DIR/frontend"
npm run dev -- --host 0.0.0.0 --port 5173 &
FRONTEND_PID=$!

echo "Backend PID: $BACKEND_PID (port 8000)"
echo "Frontend PID: $FRONTEND_PID (port 5173)"
echo "Dev mode: http://$(hostname -I | awk '{print $1}'):5173"
echo "Press Ctrl+C to stop both servers."

trap "kill $BACKEND_PID $FRONTEND_PID" EXIT
wait
