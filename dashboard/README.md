# OneBuk Mission Control Dashboard

Real-time project dashboard for the OneBuk / IAECLS Agent Village.

## Features

- **Pi 4 Hardware Telemetry** — Live temperature, RAM, CPU, throttle status via SSH
- **Task Management Board** — Kanban-style task tracking for Agent Village teams
- **QA Ticket Tracker** — Track bugs, enhancements, regressions raised by QA
- **Meeting Log & Reports** — Record meetings and view engineering reports

## Quick Start

```bash
# Install dependencies (if not already installed)
pip install -r requirements.txt

# Start the dashboard
python server.py
```

Then open **http://localhost:8501** in your browser.

## Architecture

- **Backend:** FastAPI (Python) serving REST API + static files
- **Frontend:** Vanilla HTML/CSS/JS single-page application
- **Database:** SQLite (`data/dashboard.db`) — auto-created on first run
- **Pi Telemetry:** SSH polling every 15 seconds with 10-second timeouts

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/pi/status` | Pi connection status |
| `GET` | `/api/pi/telemetry` | Full Pi hardware telemetry |
| `GET/POST` | `/api/tasks` | List / create tasks |
| `PUT/DELETE` | `/api/tasks/{id}` | Update / delete task |
| `GET/POST` | `/api/tickets` | List / create QA tickets |
| `PUT/DELETE` | `/api/tickets/{id}` | Update / delete ticket |
| `GET/POST` | `/api/meetings` | List / create meetings |
| `GET` | `/api/reports` | Engineering report registry |
