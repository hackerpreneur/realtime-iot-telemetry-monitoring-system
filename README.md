# Telemetry API

A real-time IoT telemetry monitoring system built with FastAPI, featuring data validation, live dashboards, and device quality tracking.

---

## Problem Statement

In IoT ecosystems, managing telemetry data from multiple devices presents several challenges:

1. **Data Ingestion** - Devices continuously send sensor readings that need to be collected and stored efficiently
2. **Data Quality** - Not all incoming data is valid; sensors can malfunction or send corrupted readings
3. **Real-time Monitoring** - Operations teams need to visualize device health and metrics in real-time
4. **Quality Tracking** - Identifying which devices produce reliable data vs. those sending invalid readings

**Goal:** Build a lightweight, extensible system that ingests telemetry data, validates it against defined rules, stores valid records, and provides a real-time dashboard with data quality insights.

---

## Solution Approach

We adopted an **iterative development** approach, building the system incrementally:

### Phase 1: Foundation
- Created sample telemetry data (CSV) to establish the data schema
- Built a basic FastAPI application with GET endpoints to read and filter data
- Defined a Pydantic model for type safety

### Phase 2: Data Ingestion
- Added POST endpoint to accept new telemetry records
- Implemented data persistence to CSV storage

### Phase 3: Simulation & Testing
- Built a data simulator to generate realistic device readings
- Initially wrote directly to storage, later refactored to use the API

### Phase 4: Visualization
- Created a real-time dashboard with Chart.js
- Added per-device graphs, status indicators, and auto-refresh
- Implemented rolling averages to smooth noisy data

### Phase 5: Data Quality
- Added comprehensive validation rules (ranges, formats, patterns)
- Enabled CORS for cross-origin dashboard access
- Refactored simulator to route all data through the API validation layer
- Added invalid data generation to test validation
- Implemented quality tracking with accepted/rejected counts per device
- Built device ranking system based on data quality scores

---

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Data Simulator │────▶│   FastAPI App   │◀────│    Dashboard    │
│  (Python)       │ POST│   (main.py)     │ GET │   (HTML/JS)     │
└─────────────────┘     └────────┬────────┘     └─────────────────┘
                                 │
                        ┌────────┴────────┐
                        │   Validation    │
                        │   (Pydantic)    │
                        └────────┬────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │  CSV Storage    │
                        │ (telemetry.csv) │
                        └─────────────────┘
```

---

## Features

| Feature | Description |
|---------|-------------|
| **REST API** | Full CRUD operations for telemetry data |
| **Data Validation** | Strict input validation with detailed error messages |
| **Real-time Dashboard** | Live charts with auto-refresh |
| **Rolling Averages** | Smoothed data visualization (last 5 readings) |
| **Quality Tracking** | Accepted/rejected counts per device |
| **Device Ranking** | Quality score leaderboard (% of valid submissions) |
| **Data Simulator** | Generates realistic + invalid test data |

---

## Project Structure

```
├── main.py              # FastAPI application
├── dashboard.html       # Real-time monitoring dashboard
├── data_simulator.py    # Telemetry data generator
├── telemetry_data.csv   # Data storage
└── README.md
```

---

## Data Schema & Validation

| Field | Type | Validation |
|-------|------|------------|
| `timestamp` | string | ISO 8601 format |
| `device_id` | string | Pattern: `DEV###` |
| `temperature` | float | -50°C to 60°C |
| `humidity` | float | 0% to 100% |
| `pressure` | float | 900 to 1100 hPa |
| `battery_level` | int | 0% to 100% |
| `status` | string | `active` or `inactive` |

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Welcome message |
| `GET` | `/dashboard` | Monitoring dashboard |
| `GET` | `/health` | Health check |
| `GET` | `/stats` | Submission statistics & device ranking |
| `GET` | `/telemetry` | Get all telemetry data |
| `GET` | `/telemetry?device_id=DEV001` | Filter by device |
| `GET` | `/telemetry/{device_id}` | Get device data |
| `POST` | `/telemetry` | Create new telemetry record |
| `PUT` | `/telemetry/{device_id}/{timestamp}` | Update a specific record |
| `DELETE` | `/telemetry/{device_id}/{timestamp}` | Delete a specific record |
| `DELETE` | `/telemetry/{device_id}` | Delete all records for a device |

---

## Quick Start

### 1. Install Dependencies

```bash
pip install fastapi uvicorn requests
```

### 2. Start the API

```bash
uvicorn main:app --reload
```

### 3. Open Dashboard

Navigate to: `http://localhost:8000/dashboard`

### 4. Run Data Simulator (Optional)

```bash
python data_simulator.py
```

---

## Dashboard

The dashboard displays:

- **Stats Bar** - Device count, active devices, records, temperature, accepted/rejected counts
- **Device Charts** - Temperature, humidity, and battery trends per device
- **Quality Ranking** - Devices ranked by data quality score with medals (🥇🥈🥉)
- **Status Indicators** - Green (active) / Red (inactive) per device

---

## API Documentation

Interactive docs available at:
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

---

## Example Requests

**Ingest Data:**
```bash
curl -X POST "http://localhost:8000/telemetry" \
  -H "Content-Type: application/json" \
  -d '{
    "timestamp": "2026-01-08T10:00:00Z",
    "device_id": "DEV001",
    "temperature": 22.5,
    "humidity": 45.0,
    "pressure": 1013.0,
    "battery_level": 85,
    "status": "active"
  }'
```

**Update a Record:**
```bash
curl -X PUT "http://localhost:8000/telemetry/DEV001/2026-01-08T10:00:00Z" \
  -H "Content-Type: application/json" \
  -d '{
    "temperature": 25.0,
    "status": "inactive"
  }'
```

**Delete a Specific Record:**
```bash
curl -X DELETE "http://localhost:8000/telemetry/DEV001/2026-01-08T10:00:00Z"
```

**Delete All Records for a Device:**
```bash
curl -X DELETE "http://localhost:8000/telemetry/DEV001"
```

**Get Statistics:**
```bash
curl http://localhost:8000/stats
```

---

## Tech Stack

- **Backend:** Python, FastAPI, Pydantic
- **Frontend:** HTML, CSS, JavaScript, Chart.js
- **Storage:** CSV (for simplicity)

---

## License

MIT License
