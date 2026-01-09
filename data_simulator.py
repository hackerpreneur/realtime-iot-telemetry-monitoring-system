"""
Telemetry Data Simulator
Generates and sends simulated IoT telemetry data via the API.
Occasionally generates invalid data to test validation.
"""

import random
import time
from datetime import datetime
import requests

# Configuration
API_URL = "http://localhost:8000/telemetry"
INTERVAL_SECONDS = 5  # How often to add new data
DEVICES = ["DEV001", "DEV002", "DEV003", "DEV004", "DEV005"]
INVALID_DATA_CHANCE = 0.2  # 20% chance to generate invalid data

# Simulated device states (to make data more realistic)
device_states = {
    device: {
        "temperature": random.uniform(18.0, 26.0),
        "humidity": random.uniform(35.0, 55.0),
        "pressure": random.uniform(1010.0, 1015.0),
        "battery_level": random.randint(70, 100),
        "status": "active"
    }
    for device in DEVICES
}


def simulate_reading(device_id: str) -> dict:
    """Generate a simulated telemetry reading for a device."""
    state = device_states[device_id]
    
    # Add more variation - occasional larger changes for interesting graphs
    if random.random() < 0.2:  # 20% chance of bigger change
        state["temperature"] += random.uniform(-3.0, 3.0)
    else:
        state["temperature"] += random.uniform(-1.0, 1.0)
    state["temperature"] = max(10.0, min(40.0, state["temperature"]))
    
    if random.random() < 0.2:
        state["humidity"] += random.uniform(-8.0, 8.0)
    else:
        state["humidity"] += random.uniform(-3.0, 3.0)
    state["humidity"] = max(15.0, min(90.0, state["humidity"]))
    
    if random.random() < 0.2:
        state["pressure"] += random.uniform(-2.0, 2.0)
    else:
        state["pressure"] += random.uniform(-0.5, 0.5)
    state["pressure"] = max(995.0, min(1030.0, state["pressure"]))
    
    # Battery slowly drains
    if random.random() < 0.3:
        state["battery_level"] = max(0, state["battery_level"] - 1)
    
    # Occasionally change status
    if random.random() < 0.05:
        state["status"] = "inactive" if state["status"] == "active" else "active"
    
    return {
        "timestamp": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "device_id": device_id,
        "temperature": round(state["temperature"], 1),
        "humidity": round(state["humidity"], 1),
        "pressure": round(state["pressure"], 2),
        "battery_level": state["battery_level"],
        "status": state["status"]
    }


def generate_invalid_data() -> tuple[dict, str]:
    """Generate intentionally invalid data to test validation."""
    invalid_type = random.choice([
        "bad_timestamp",
        "bad_device_id",
        "temp_too_high",
        "temp_too_low",
        "humidity_out_of_range",
        "pressure_out_of_range",
        "battery_out_of_range",
        "invalid_status"
    ])
    
    # Start with valid base data - use random device so rejections are distributed
    base_device = random.choice(DEVICES)
    data = {
        "timestamp": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "device_id": base_device,
        "temperature": 22.5,
        "humidity": 45.0,
        "pressure": 1013.0,
        "battery_level": 80,
        "status": "active"
    }
    
    # Introduce specific invalid value
    if invalid_type == "bad_timestamp":
        data["timestamp"] = "not-a-valid-timestamp"
        reason = "Invalid timestamp format"
    elif invalid_type == "bad_device_id":
        data["device_id"] = random.choice(["DEVICE1", "dev001", "ABC123", "DEV1", "DEV0001"])
        reason = f"Invalid device_id: {data['device_id']}"
    elif invalid_type == "temp_too_high":
        data["temperature"] = random.uniform(70, 100)
        reason = f"Temperature too high: {data['temperature']:.1f}°C"
    elif invalid_type == "temp_too_low":
        data["temperature"] = random.uniform(-80, -55)
        reason = f"Temperature too low: {data['temperature']:.1f}°C"
    elif invalid_type == "humidity_out_of_range":
        data["humidity"] = random.choice([random.uniform(-20, -1), random.uniform(101, 150)])
        reason = f"Humidity out of range: {data['humidity']:.1f}%"
    elif invalid_type == "pressure_out_of_range":
        data["pressure"] = random.choice([random.uniform(500, 850), random.uniform(1150, 1300)])
        reason = f"Pressure out of range: {data['pressure']:.1f} hPa"
    elif invalid_type == "battery_out_of_range":
        data["battery_level"] = random.choice([random.randint(-50, -1), random.randint(101, 200)])
        reason = f"Battery out of range: {data['battery_level']}%"
    elif invalid_type == "invalid_status":
        data["status"] = random.choice(["online", "offline", "unknown", "running", ""])
        reason = f"Invalid status: '{data['status']}'"
    
    return data, reason


def send_to_api(data: dict) -> tuple[bool, str]:
    """Send telemetry data to the API endpoint. Returns (success, error_message)."""
    try:
        response = requests.post(API_URL, json=data)
        if response.status_code == 200:
            return True, ""
        elif response.status_code == 422:
            # Validation error
            error_detail = response.json().get("detail", [])
            if error_detail:
                msg = error_detail[0].get("msg", "Validation error")
                return False, f"Validation failed: {msg}"
            return False, "Validation error"
        else:
            return False, f"HTTP {response.status_code}"
    except requests.exceptions.ConnectionError:
        return False, "Connection error"


def main():
    print(f"🚀 Telemetry Data Simulator Started")
    print(f"🌐 Sending to: {API_URL}")
    print(f"⏱️  Interval: {INTERVAL_SECONDS} seconds")
    print(f"📡 Devices: {', '.join(DEVICES)}")
    print(f"⚠️  Invalid data chance: {INVALID_DATA_CHANCE * 100:.0f}%")
    print("-" * 60)
    print("Press Ctrl+C to stop\n")
    
    record_count = 0
    validation_errors = 0
    connection_errors = 0
    
    try:
        while True:
            # Decide whether to send valid or invalid data
            if random.random() < INVALID_DATA_CHANCE:
                # Generate invalid data
                data, invalid_reason = generate_invalid_data()
                print(f"🧪 Testing invalid data: {invalid_reason}")
            else:
                # Generate valid data
                device_id = random.choice(DEVICES)
                data = simulate_reading(device_id)
                invalid_reason = None
            
            success, error_msg = send_to_api(data)
            
            if success:
                record_count += 1
                print(f"✅ [{record_count}] {data['timestamp']} | {data['device_id']} | "
                      f"Temp: {data['temperature']}°C | Humidity: {data['humidity']}% | "
                      f"Battery: {data['battery_level']}% | {data['status']}")
            elif "Validation" in error_msg:
                validation_errors += 1
                print(f"🚫 [{validation_errors}] {error_msg}")
            else:
                connection_errors += 1
                print(f"❌ {error_msg}. Is the API running at {API_URL}?")
            
            time.sleep(INTERVAL_SECONDS)
            
    except KeyboardInterrupt:
        print(f"\n\n" + "=" * 60)
        print(f"✅ Simulator stopped.")
        print(f"   📊 Records sent successfully: {record_count}")
        print(f"   🚫 Validation errors (expected): {validation_errors}")
        print(f"   ❌ Connection errors: {connection_errors}")
        print("=" * 60)


if __name__ == "__main__":
    main()