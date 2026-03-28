"""
tests.py — Drone Security Analyst Agent
=========================================
Automated test cases to verify the whole system works correctly.
Run this file to check everything is working before submitting.

Tests cover:
  1. Simulator     — data is generated correctly
  2. Database      — save and retrieve works
  3. Alert engine  — right alerts fire for right situations
  4. Search        — keyword search returns correct results
  5. Agent         — analysis produces expected structure
"""

import sys
import os


def run_test(name: str, passed: bool, detail: str = "") -> bool:
    """Helper to print a test result."""
    icon = "✅" if passed else "❌"
    print(f"  {icon} {name}")
    if not passed and detail:
        print(f"       ↳ {detail}")
    return passed


def test_simulator():
    """Tests that the simulator generates valid data."""
    print("\n[1] SIMULATOR TESTS")
    from simulator import run_simulation, generate_telemetry, generate_frame
    from datetime import datetime

    results = []

    frames = run_simulation(num_frames=5, start_hour=0)
    results.append(run_test(
        "Generates correct number of frames",
        len(frames) == 5,
        f"Expected 5, got {len(frames)}"
    ))

    f = frames[0]
    for key in ["frame", "time", "location", "object", "activity", "description", "is_night"]:
        results.append(run_test(
            f"Frame has '{key}' field",
            key in f,
            f"Missing key: {key}"
        ))

    results.append(run_test(
        "Frame numbers are sequential",
        [f["frame"] for f in frames] == [1, 2, 3, 4, 5],
        f"Got: {[f['frame'] for f in frames]}"
    ))

    night_frames = run_simulation(num_frames=3, start_hour=23)
    results.append(run_test(
        "Night-time frames marked is_night=True",
        all(f["is_night"] for f in night_frames),
        "Some night frames not marked as night"
    ))

    day_frames = run_simulation(num_frames=3, start_hour=10)
    results.append(run_test(
        "Day-time frames marked is_night=False",
        all(not f["is_night"] for f in day_frames),
        "Some day frames incorrectly marked as night"
    ))

    return results


def test_database():
    """Tests that database save and retrieve works correctly."""
    print("\n[2] DATABASE TESTS")
    from database import (
        reset_database, save_event, save_frame, save_alert,
        get_all_events, get_all_alerts, search_frames, get_frames_by_time
    )

    results = []

    # Start fresh
    reset_database()

    sample_frame = {
        "frame": 1, "time": "00:01", "location": "main gate",
        "object": "Blue Ford F150", "activity": "loitering near the gate",
        "description": "Frame 1 — Blue Ford F150 loitering at main gate.",
        "is_night": True, "altitude": 45.0, "battery": 80, "speed": 2.5,
    }

    save_event(sample_frame)
    save_frame(sample_frame)

    events = get_all_events()
    results.append(run_test(
        "Event saved and retrieved",
        len(events) == 1,
        f"Expected 1 event, got {len(events)}"
    ))
    results.append(run_test(
        "Event has correct object",
        events[0]["object"] == "Blue Ford F150",
        f"Got: {events[0].get('object')}"
    ))
    results.append(run_test(
        "Event has correct location",
        events[0]["location"] == "main gate",
        f"Got: {events[0].get('location')}"
    ))

    # Test search
    found = search_frames("Ford")
    results.append(run_test(
        "Search by object keyword works (Ford)",
        len(found) == 1,
        f"Expected 1, got {len(found)}"
    ))

    found_loc = search_frames("main gate")
    results.append(run_test(
        "Search by location works (main gate)",
        len(found_loc) == 1,
        f"Expected 1, got {len(found_loc)}"
    ))

    found_time = get_frames_by_time("00:01")
    results.append(run_test(
        "Search by time works (00:01)",
        len(found_time) == 1,
        f"Expected 1, got {len(found_time)}"
    ))

    # Test alert saving
    sample_alert = {
        "frame": 1, "time": "00:01", "location": "main gate",
        "severity": "HIGH",
        "message": "Person loitering at main gate during night hours."
    }
    save_alert(sample_alert)
    alerts = get_all_alerts()
    results.append(run_test(
        "Alert saved and retrieved",
        len(alerts) == 1,
        f"Expected 1, got {len(alerts)}"
    ))
    results.append(run_test(
        "Alert has correct severity",
        alerts[0]["severity"] == "HIGH",
        f"Got: {alerts[0].get('severity')}"
    ))

    return results


def test_alert_engine():
    """Tests that alert rules fire correctly."""
    print("\n[3] ALERT ENGINE TESTS")
    from alert_engine import evaluate_frame

    results = []

    # Should trigger HIGH — night loitering
    frame_loiter = {
        "frame": 1, "time": "00:01", "location": "main gate",
        "object": "Person in dark hoodie",
        "activity": "loitering near the gate",
        "description": "...", "is_night": True,
        "altitude": 45.0, "battery": 80, "speed": 0.0
    }
    alerts = evaluate_frame(frame_loiter)
    results.append(run_test(
        "Night loitering triggers HIGH alert",
        any(a["severity"] == "HIGH" for a in alerts),
        f"Alerts found: {[a['severity'] for a in alerts]}"
    ))

    # Should trigger HIGH — dark hoodie at night
    frame_hoodie = {
        "frame": 2, "time": "23:55", "location": "back fence",
        "object": "Person in dark hoodie",
        "activity": "approaching the building",
        "description": "...", "is_night": True,
        "altitude": 40.0, "battery": 75, "speed": 1.2
    }
    alerts_hoodie = evaluate_frame(frame_hoodie)
    results.append(run_test(
        "Night hoodie suspect triggers HIGH alert",
        any(a["severity"] == "HIGH" for a in alerts_hoodie),
        f"Alerts found: {[a['severity'] for a in alerts_hoodie]}"
    ))

    # Should trigger MEDIUM — slow fence movement
    frame_fence = {
        "frame": 3, "time": "14:30", "location": "back fence",
        "object": "Bicycle",
        "activity": "moving slowly along the fence",
        "description": "...", "is_night": False,
        "altitude": 50.0, "battery": 90, "speed": 0.5
    }
    alerts_fence = evaluate_frame(frame_fence)
    results.append(run_test(
        "Slow fence movement triggers MEDIUM alert",
        any(a["severity"] == "MEDIUM" for a in alerts_fence),
        f"Alerts found: {[a['severity'] for a in alerts_fence]}"
    ))

    # Should trigger NO alert — normal daytime activity
    frame_normal = {
        "frame": 4, "time": "10:00", "location": "parking lot",
        "object": "Security guard",
        "activity": "entering the property",
        "description": "...", "is_night": False,
        "altitude": 45.0, "battery": 95, "speed": 3.0
    }
    alerts_normal = evaluate_frame(frame_normal)
    results.append(run_test(
        "Normal daytime activity triggers no alert",
        len(alerts_normal) == 0,
        f"Unexpected alerts: {alerts_normal}"
    ))

    # Should trigger LOW — low battery
    frame_battery = {
        "frame": 5, "time": "12:00", "location": "rooftop",
        "object": "Security guard",
        "activity": "exiting through the side door",
        "description": "...", "is_night": False,
        "altitude": 45.0, "battery": 15, "speed": 0.0
    }
    alerts_battery = evaluate_frame(frame_battery)
    results.append(run_test(
        "Low battery (<20%) triggers LOW alert",
        any(a["severity"] == "LOW" for a in alerts_battery),
        f"Alerts found: {[a['severity'] for a in alerts_battery]}"
    ))

    return results


def test_agent():
    """Tests that the AI agent produces valid structured output."""
    print("\n[4] AGENT TESTS")
    from agent import analyse_frame

    results = []

    test_frame = {
        "frame": 1, "time": "00:01", "location": "main gate",
        "object": "Person in dark hoodie",
        "activity": "loitering near the gate",
        "description": "Frame 1 — Person loitering at main gate.",
        "is_night": True, "altitude": 45.0, "battery": 80, "speed": 0.0
    }

    analysis = analyse_frame(test_frame)

    for key in ["object_detected", "activity_summary", "risk_level", "log_entry", "recommendation"]:
        results.append(run_test(
            f"Analysis has '{key}' field",
            key in analysis,
            f"Missing key: {key}"
        ))

    results.append(run_test(
        "Risk level is a valid value",
        analysis.get("risk_level") in ["NONE", "LOW", "MEDIUM", "HIGH"],
        f"Got: {analysis.get('risk_level')}"
    ))

    results.append(run_test(
        "Log entry is a non-empty string",
        isinstance(analysis.get("log_entry"), str) and len(analysis["log_entry"]) > 5,
        f"Got: {analysis.get('log_entry')}"
    ))

    results.append(run_test(
        "Recommendation is a non-empty string",
        isinstance(analysis.get("recommendation"), str) and len(analysis["recommendation"]) > 3,
        f"Got: {analysis.get('recommendation')}"
    ))

    return results


def test_search():
    """Tests that search returns correct results from the database."""
    print("\n[5] SEARCH TESTS")
    from database import reset_database, save_frame
    from search import search_by_object, search_by_location, search_by_time

    results = []

    reset_database()

    frames = [
        {"frame": 1, "time": "00:01", "location": "main gate",
         "object": "Blue Ford F150", "activity": "loitering near the gate",
         "description": "Frame 1.", "is_night": True},
        {"frame": 2, "time": "12:00", "location": "garage",
         "object": "Red sedan", "activity": "parked and unattended",
         "description": "Frame 2.", "is_night": False},
        {"frame": 3, "time": "00:01", "location": "main gate",
         "object": "Person in dark hoodie", "activity": "approaching the building",
         "description": "Frame 3.", "is_night": True},
    ]
    for f in frames:
        save_frame(f)

    found_truck = search_by_object("Ford")
    results.append(run_test(
        "Search 'Ford' returns 1 result",
        len(found_truck) == 1,
        f"Expected 1, got {len(found_truck)}"
    ))

    found_gate = search_by_location("main gate")
    results.append(run_test(
        "Search location 'main gate' returns 2 results",
        len(found_gate) == 2,
        f"Expected 2, got {len(found_gate)}"
    ))

    found_time = search_by_time("00:01")
    results.append(run_test(
        "Search time '00:01' returns 2 results",
        len(found_time) == 2,
        f"Expected 2, got {len(found_time)}"
    ))

    found_none = search_by_object("elephant")
    results.append(run_test(
        "Search for non-existent keyword returns 0 results",
        len(found_none) == 0,
        f"Expected 0, got {len(found_none)}"
    ))

    return results


def run_all_tests():
    """Runs the complete test suite and prints a summary."""
    print("\n" + "=" * 60)
    print("  DRONE SECURITY AGENT — TEST SUITE")
    print("=" * 60)

    all_results = []
    all_results += test_simulator()
    all_results += test_database()
    all_results += test_alert_engine()
    all_results += test_agent()
    all_results += test_search()

    passed = sum(all_results)
    total  = len(all_results)
    failed = total - passed

    print("\n" + "=" * 60)
    print(f"  RESULTS: {passed}/{total} tests passed")
    if failed:
        print(f"  ❌ {failed} test(s) FAILED — check output above")
    else:
        print("  🎉 All tests passed!")
    print("=" * 60 + "\n")

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)