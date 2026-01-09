from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.exceptions import RequestValidationError
from starlette.responses import JSONResponse
from pydantic import BaseModel, field_validator
from datetime import datetime
from collections import defaultdict
import csv
import re
import json
import os
from typing import Optional

app = FastAPI(title="Telemetry API", version="1.0.0")

# Stats file path
STATS_FILE = "submission_stats.json"


def load_stats():
    """Load submission stats from file"""
    if os.path.exists(STATS_FILE):
        try:
            with open(STATS_FILE, "r") as f:
                data = json.load(f)
                return {
                    "accepted": defaultdict(int, data.get("accepted", {})),
                    "rejected": defaultdict(int, data.get("rejected", {})),
                    "total_accepted": data.get("total_accepted", 0),
                    "total_rejected": data.get("total_rejected", 0)
                }
        except:
            pass
    return {
        "accepted": defaultdict(int),
        "rejected": defaultdict(int),
        "total_accepted": 0,
        "total_rejected": 0
    }


def save_stats():
    """Save submission stats to file"""
    with open(STATS_FILE, "w") as f:
        json.dump({
            "accepted": dict(submission_stats["accepted"]),
            "rejected": dict(submission_stats["rejected"]),
            "total_accepted": submission_stats["total_accepted"],
            "total_rejected": submission_stats["total_rejected"]
        }, f)


# Load stats on startup
submission_stats = load_stats()

# Enable CORS for the dashboard
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Custom exception handler to track rejected submissions
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Try to extract device_id from the request body
    try:
        body = await request.json()
        device_id = body.get("device_id", "unknown")
    except:
        device_id = "unknown"
    
    # Track the rejection and save
    submission_stats["rejected"][device_id] += 1
    submission_stats["total_rejected"] += 1
    save_stats()
    
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors()}
    )


class TelemetryData(BaseModel):
    timestamp: str
    device_id: str
    temperature: float
    humidity: float
    pressure: float
    battery_level: int
    status: str

    @field_validator('timestamp')
    @classmethod
    def validate_timestamp(cls, v):
        """Ensure timestamp is valid ISO 8601 format"""
        try:
            datetime.fromisoformat(v.replace('Z', '+00:00'))
        except ValueError:
            raise ValueError('Invalid timestamp format. Use ISO 8601 (e.g., 2026-01-08T10:00:00Z)')
        return v

    @field_validator('device_id')
    @classmethod
    def validate_device_id(cls, v):
        """Ensure device_id matches expected pattern (e.g., DEV001)"""
        if not re.match(r'^DEV\d{3}$', v):
            raise ValueError('device_id must match pattern DEV### (e.g., DEV001)')
        return v

    @field_validator('temperature')
    @classmethod
    def validate_temperature(cls, v):
        """Temperature must be between -50°C and 60°C"""
        if not -50 <= v <= 60:
            raise ValueError('Temperature must be between -50 and 60°C')
        return v

    @field_validator('humidity')
    @classmethod
    def validate_humidity(cls, v):
        """Humidity must be between 0% and 100%"""
        if not 0 <= v <= 100:
            raise ValueError('Humidity must be between 0 and 100%')
        return v

    @field_validator('pressure')
    @classmethod
    def validate_pressure(cls, v):
        """Atmospheric pressure must be between 900 and 1100 hPa"""
        if not 900 <= v <= 1100:
            raise ValueError('Pressure must be between 900 and 1100 hPa')
        return v

    @field_validator('battery_level')
    @classmethod
    def validate_battery_level(cls, v):
        """Battery level must be between 0% and 100%"""
        if not 0 <= v <= 100:
            raise ValueError('Battery level must be between 0 and 100%')
        return v

    @field_validator('status')
    @classmethod
    def validate_status(cls, v):
        """Status must be 'active' or 'inactive'"""
        if v not in ['active', 'inactive']:
            raise ValueError("Status must be 'active' or 'inactive'")
        return v


@app.get("/")
def root():
    return {"message": "Welcome to the Telemetry API"}


@app.get("/dashboard")
def dashboard():
    """Serve the dashboard HTML page"""
    return FileResponse("dashboard.html")


@app.get("/docs-page")
def docs_page():
    """Serve the documentation HTML page"""
    return FileResponse("docs.html")


@app.get("/readme")
def get_readme():
    """Serve the README.md file content"""
    from fastapi.responses import PlainTextResponse
    try:
        with open("README.md", "r", encoding="utf-8") as f:
            content = f.read()
        return PlainTextResponse(content)
    except FileNotFoundError:
        return PlainTextResponse("# Documentation\n\nREADME.md not found.")


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/stats")
def get_stats():
    """Get submission statistics including accepted/rejected counts and device quality ranking"""
    # Calculate quality score for each device (percentage of accepted submissions)
    device_quality = []
    all_devices = set(submission_stats["accepted"].keys()) | set(submission_stats["rejected"].keys())
    
    for device_id in all_devices:
        # Only include valid device IDs (DEV###) in ranking
        if not re.match(r'^DEV\d{3}$', device_id):
            continue
            
        accepted = submission_stats["accepted"].get(device_id, 0)
        rejected = submission_stats["rejected"].get(device_id, 0)
        total = accepted + rejected
        
        if total > 0:
            quality_score = (accepted / total) * 100
        else:
            quality_score = 100.0
        
        device_quality.append({
            "device_id": device_id,
            "accepted": accepted,
            "rejected": rejected,
            "total": total,
            "quality_score": round(quality_score, 1)
        })
    
    # Sort by quality score (highest first), then by total submissions
    device_quality.sort(key=lambda x: (-x["quality_score"], -x["total"]))
    
    return {
        "total_accepted": submission_stats["total_accepted"],
        "total_rejected": submission_stats["total_rejected"],
        "device_ranking": device_quality
    }


@app.get("/telemetry")
def get_telemetry(device_id: Optional[str] = None):
    """Get all telemetry data, optionally filtered by device_id"""
    data = []
    with open("telemetry_data.csv", "r") as file:
        reader = csv.DictReader(file)
        for row in reader:
            if device_id is None or row["device_id"] == device_id:
                data.append({
                    "timestamp": row["timestamp"],
                    "device_id": row["device_id"],
                    "temperature": float(row["temperature"]),
                    "humidity": float(row["humidity"]),
                    "pressure": float(row["pressure"]),
                    "battery_level": int(row["battery_level"]),
                    "status": row["status"]
                })
    return {"data": data, "count": len(data)}


@app.get("/telemetry/{device_id}")
def get_device_telemetry(device_id: str):
    """Get telemetry data for a specific device"""
    return get_telemetry(device_id=device_id)


@app.post("/telemetry")
def create_telemetry(data: TelemetryData):
    """Ingest a new telemetry record"""
    # Track accepted submission and save
    submission_stats["accepted"][data.device_id] += 1
    submission_stats["total_accepted"] += 1
    save_stats()
    
    with open("telemetry_data.csv", "a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([
            data.timestamp,
            data.device_id,
            data.temperature,
            data.humidity,
            data.pressure,
            data.battery_level,
            data.status
        ])
    return {"message": "Telemetry data ingested successfully", "data": data}


class TelemetryUpdate(BaseModel):
    """Model for partial updates - all fields optional"""
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    pressure: Optional[float] = None
    battery_level: Optional[int] = None
    status: Optional[str] = None

    @field_validator('temperature')
    @classmethod
    def validate_temperature(cls, v):
        if v is not None and not -50 <= v <= 60:
            raise ValueError('Temperature must be between -50 and 60°C')
        return v

    @field_validator('humidity')
    @classmethod
    def validate_humidity(cls, v):
        if v is not None and not 0 <= v <= 100:
            raise ValueError('Humidity must be between 0 and 100%')
        return v

    @field_validator('pressure')
    @classmethod
    def validate_pressure(cls, v):
        if v is not None and not 900 <= v <= 1100:
            raise ValueError('Pressure must be between 900 and 1100 hPa')
        return v

    @field_validator('battery_level')
    @classmethod
    def validate_battery_level(cls, v):
        if v is not None and not 0 <= v <= 100:
            raise ValueError('Battery level must be between 0 and 100%')
        return v

    @field_validator('status')
    @classmethod
    def validate_status(cls, v):
        if v is not None and v not in ['active', 'inactive']:
            raise ValueError("Status must be 'active' or 'inactive'")
        return v


def read_all_records():
    """Read all records from CSV"""
    records = []
    with open("telemetry_data.csv", "r") as file:
        reader = csv.DictReader(file)
        for row in reader:
            records.append(row)
    return records


def write_all_records(records):
    """Write all records to CSV"""
    with open("telemetry_data.csv", "w", newline="") as file:
        fieldnames = ["timestamp", "device_id", "temperature", "humidity", "pressure", "battery_level", "status"]
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


@app.put("/telemetry/{device_id}/{timestamp}")
def update_telemetry(device_id: str, timestamp: str, update_data: TelemetryUpdate):
    """Update a specific telemetry record by device_id and timestamp"""
    records = read_all_records()
    
    # URL decode the timestamp (replace space with T if needed)
    timestamp = timestamp.replace(" ", "T")
    
    found = False
    for record in records:
        if record["device_id"] == device_id and record["timestamp"] == timestamp:
            # Update only provided fields
            if update_data.temperature is not None:
                record["temperature"] = str(update_data.temperature)
            if update_data.humidity is not None:
                record["humidity"] = str(update_data.humidity)
            if update_data.pressure is not None:
                record["pressure"] = str(update_data.pressure)
            if update_data.battery_level is not None:
                record["battery_level"] = str(update_data.battery_level)
            if update_data.status is not None:
                record["status"] = update_data.status
            found = True
            break
    
    if not found:
        raise HTTPException(status_code=404, detail=f"Record not found for device {device_id} at {timestamp}")
    
    write_all_records(records)
    return {"message": "Record updated successfully", "device_id": device_id, "timestamp": timestamp}


@app.delete("/telemetry/{device_id}/{timestamp}")
def delete_telemetry(device_id: str, timestamp: str):
    """Delete a specific telemetry record by device_id and timestamp"""
    records = read_all_records()
    
    # URL decode the timestamp
    timestamp = timestamp.replace(" ", "T")
    
    original_count = len(records)
    records = [r for r in records if not (r["device_id"] == device_id and r["timestamp"] == timestamp)]
    
    if len(records) == original_count:
        raise HTTPException(status_code=404, detail=f"Record not found for device {device_id} at {timestamp}")
    
    write_all_records(records)
    return {"message": "Record deleted successfully", "device_id": device_id, "timestamp": timestamp}


@app.delete("/telemetry/{device_id}")
def delete_device_telemetry(device_id: str):
    """Delete all telemetry records for a specific device"""
    records = read_all_records()
    
    original_count = len(records)
    records = [r for r in records if r["device_id"] != device_id]
    deleted_count = original_count - len(records)
    
    if deleted_count == 0:
        raise HTTPException(status_code=404, detail=f"No records found for device {device_id}")
    
    write_all_records(records)
    return {"message": f"Deleted {deleted_count} records for device {device_id}"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
