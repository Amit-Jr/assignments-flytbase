"""
simulator.py — Drone Security Analyst Agent
============================================
This file generates FAKE (simulated) drone data so we can test
our system without a real drone.

It produces two types of data:
  1. Telemetry  → drone position, altitude, battery, speed
  2. Video frames → text descriptions of what the camera sees

Think of it like a fake movie set — we're creating pretend
data that looks real so we can build and test everything else.
"""

import random
from datetime import datetime, timedelta


# ─────────────────────────────────────────────
#  LOCATIONS the drone patrols
# ─────────────────────────────────────────────
LOCATIONS = [
    "main gate",
    "garage",
    "back fence",
    "parking lot",
    "side entrance",
    "rooftop",
]

# ─────────────────────────────────────────────
#  OBJECTS the camera might see
# ─────────────────────────────────────────────
OBJECTS = [
    "Blue Ford F150 truck",
    "Red sedan",
    "White delivery van",
    "Person in dark hoodie",
    "Security guard",
    "Stray dog",
    "Bicycle",
    "Black SUV",
]

# ─────────────────────────────────────────────
#  ACTIVITIES the camera might observe
# ─────────────────────────────────────────────
ACTIVITIES = [
    "entering the property",
    "loitering near the gate",
    "parked and unattended",
    "moving slowly along the fence",
    "approaching the building",
    "exiting through the side door",
    "standing still for several minutes",
    "driving away at speed",
]

# ─────────────────────────────────────────────
#  SUSPICIOUS keywords — used later by alert engine
# ─────────────────────────────────────────────
SUSPICIOUS_KEYWORDS = [
    "loitering",
    "dark hoodie",
    "standing still for several minutes",
    "moving slowly along the fence",
]


def generate_telemetry(timestamp: datetime, frame_number: int) -> dict:
    """
    Generates one snapshot of drone sensor data.

    Parameters:
        timestamp    — the time this reading was taken
        frame_number — which frame this matches (e.g. frame 1, 2, 3...)

    Returns:
        A dictionary with position, altitude, battery, speed info.

    Example output:
        {
            "frame":     1,
            "time":      "00:01",
            "latitude":  18.5204,
            "longitude": 73.8567,
            "altitude":  45.2,
            "battery":   87,
            "speed":     3.4,
            "location":  "main gate"
        }
    """
    return {
        "frame":     frame_number,
        "time":      timestamp.strftime("%H:%M"),
        "latitude":  round(18.5204 + random.uniform(-0.001, 0.001), 6),
        "longitude": round(73.8567 + random.uniform(-0.001, 0.001), 6),
        "altitude":  round(random.uniform(30.0, 80.0), 1),   # meters
        "battery":   random.randint(60, 100),                 # percent
        "speed":     round(random.uniform(0.0, 8.0), 1),      # m/s
        "location":  random.choice(LOCATIONS),
    }


def generate_frame(timestamp: datetime, frame_number: int, location: str) -> dict:
    """
    Generates one fake video frame as a text description.

    In a real system this would be an actual image.
    Here we describe what the camera 'sees' using words.

    Parameters:
        timestamp    — time the frame was captured
        frame_number — sequential frame ID
        location     — where the drone is (from telemetry)

    Returns:
        A dictionary describing what's in the frame.

    Example output:
        {
            "frame":       3,
            "time":        "00:03",
            "location":    "main gate",
            "object":      "Person in dark hoodie",
            "activity":    "loitering near the gate",
            "description": "Frame 3 [00:03] — Person in dark hoodie loitering near the gate at main gate.",
            "is_night":    True
        }
    """
    obj      = random.choice(OBJECTS)
    activity = random.choice(ACTIVITIES)
    is_night = timestamp.hour >= 22 or timestamp.hour < 6

    description = (
        f"Frame {frame_number} [{timestamp.strftime('%H:%M')}] — "
        f"{obj} {activity} at {location}."
    )

    return {
        "frame":       frame_number,
        "time":        timestamp.strftime("%H:%M"),
        "location":    location,
        "object":      obj,
        "activity":    activity,
        "description": description,
        "is_night":    is_night,
    }


def run_simulation(
    num_frames: int = 10,
    start_hour: int = 0,
    start_minute: int = 0,
    minutes_between_frames: int = 1,
) -> list[dict]:
    """
    Runs the full simulation and returns a list of combined
    telemetry + video frame data.

    Parameters:
        num_frames              — how many frames to simulate (default: 10)
        start_hour              — what hour to start at (0–23, default: 0 = midnight)
        start_minute            — what minute to start at (default: 0)
        minutes_between_frames  — gap between each frame (default: 1 minute)

    Returns:
        A list of dicts, each containing both telemetry and frame data.

    Example usage:
        frames = run_simulation(num_frames=5, start_hour=23)
    """
    # Build a starting datetime (we only care about the time part)
    base_time = datetime.now().replace(
        hour=start_hour,
        minute=start_minute,
        second=0,
        microsecond=0,
    )

    results = []

    for i in range(1, num_frames + 1):
        # Each frame is N minutes after the start time
        timestamp = base_time + timedelta(minutes=(i - 1) * minutes_between_frames)

        # Generate telemetry first so we know the location
        telemetry = generate_telemetry(timestamp, i)

        # Generate the video frame using that location
        frame = generate_frame(timestamp, i, telemetry["location"])

        # Merge both into a single combined record
        combined = {**telemetry, **frame}
        results.append(combined)

    return results


def print_simulation(frames: list[dict]) -> None:
    """
    Pretty-prints the simulation output to the terminal.
    Useful for debugging and demos.

    Parameters:
        frames — the list returned by run_simulation()
    """
    print("\n" + "=" * 60)
    print("  DRONE SECURITY AGENT — SIMULATION OUTPUT")
    print("=" * 60)

    for f in frames:
        night_tag = " 🌙 NIGHT" if f["is_night"] else ""
        print(f"\n[Frame {f['frame']:02d}]{night_tag}")
        print(f"  Time      : {f['time']}")
        print(f"  Location  : {f['location']}")
        print(f"  Altitude  : {f['altitude']} m")
        print(f"  Battery   : {f['battery']}%")
        print(f"  Speed     : {f['speed']} m/s")
        print(f"  Detected  : {f['object']}")
        print(f"  Activity  : {f['activity']}")
        print(f"  Description: {f['description']}")

        # Flag suspicious activity
        is_suspicious = any(
            keyword in f["activity"] or keyword in f["object"]
            for keyword in SUSPICIOUS_KEYWORDS
        )
        if is_suspicious:
            print(f"  ⚠️  SUSPICIOUS ACTIVITY DETECTED")

    print("\n" + "=" * 60)
    print(f"  Simulation complete — {len(frames)} frames generated")
    print("=" * 60 + "\n")


# ─────────────────────────────────────────────
#  Run this file directly to see sample output
# ─────────────────────────────────────────────
if __name__ == "__main__":
    # Simulate 10 frames starting at 11:58 PM (near midnight)
    # This is good for testing night-time alert rules
    frames = run_simulation(
        num_frames=10,
        start_hour=23,
        start_minute=58,
        minutes_between_frames=1,
    )
    print_simulation(frames)