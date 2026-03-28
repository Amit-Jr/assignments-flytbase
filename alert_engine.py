"""
alert_engine.py — Drone Security Analyst Agent
===============================================
This file contains all the alert rules.
It looks at each frame and decides: "Is this suspicious?"
If yes → it creates an alert with a severity level.

Severity levels:
  HIGH   → Immediate danger (person loitering at night)
  MEDIUM → Needs attention (unattended vehicle)
  LOW    → Just informational (unusual time activity)
"""


# ─────────────────────────────────────────────
#  RULE DEFINITIONS
#  Each rule is a dict with:
#    - name       : what the rule is called
#    - check      : a function that returns True if rule fires
#    - severity   : HIGH / MEDIUM / LOW
#    - message_fn : builds the alert message string
# ─────────────────────────────────────────────

RULES = [
    {
        "name": "Night loitering",
        "check": lambda f: f["is_night"] and "loitering" in f["activity"],
        "severity": "HIGH",
        "message_fn": lambda f: (
            f"Person loitering at {f['location']} during night hours [{f['time']}]. "
            f"Immediate attention required."
        ),
    },
    {
        "name": "Night intruder",
        "check": lambda f: (
            f["is_night"]
            and "hoodie" in f["object"].lower()
        ),
        "severity": "HIGH",
        "message_fn": lambda f: (
            f"Suspicious individual (dark hoodie) spotted at {f['location']} [{f['time']}]. "
            f"Possible intrusion attempt."
        ),
    },
    {
        "name": "Slow fence movement",
        "check": lambda f: "slowly along the fence" in f["activity"],
        "severity": "MEDIUM",
        "message_fn": lambda f: (
            f"{f['object']} moving slowly along fence at {f['location']} [{f['time']}]. "
            f"Possible perimeter breach attempt."
        ),
    },
    {
        "name": "Unattended vehicle at night",
        "check": lambda f: (
            f["is_night"]
            and "parked and unattended" in f["activity"]
            and any(v in f["object"].lower() for v in ["truck", "van", "sedan", "suv"])
        ),
        "severity": "MEDIUM",
        "message_fn": lambda f: (
            f"Unattended vehicle ({f['object']}) at {f['location']} [{f['time']}]. "
            f"Vehicle left on property after hours."
        ),
    },
    {
        "name": "Still for several minutes",
        "check": lambda f: "standing still for several minutes" in f["activity"],
        "severity": "MEDIUM",
        "message_fn": lambda f: (
            f"{f['object']} stationary for extended period at {f['location']} [{f['time']}]."
        ),
    },
    {
        "name": "Night gate approach",
        "check": lambda f: (
            f["is_night"]
            and f["location"] == "main gate"
            and "approaching" in f["activity"]
        ),
        "severity": "HIGH",
        "message_fn": lambda f: (
            f"Unknown entity approaching main gate at night [{f['time']}]. "
            f"Security check advised."
        ),
    },
    {
        "name": "Low battery warning",
        "check": lambda f: f.get("battery", 100) < 20,
        "severity": "LOW",
        "message_fn": lambda f: (
            f"Drone battery critically low ({f['battery']}%) at {f['location']} [{f['time']}]. "
            f"Return to dock recommended."
        ),
    },
]


def evaluate_frame(frame: dict) -> list[dict]:
    """
    Runs all rules against a single frame.
    Returns a list of alerts triggered (can be more than one).

    Parameters:
        frame — one combined telemetry+video frame dict

    Returns:
        List of alert dicts, empty if nothing triggered.

    Example output:
        [
          {
            "frame":    3,
            "time":     "00:01",
            "location": "main gate",
            "severity": "HIGH",
            "message":  "Person loitering at main gate during night hours [00:01]."
          }
        ]
    """
    triggered = []

    for rule in RULES:
        try:
            if rule["check"](frame):
                alert = {
                    "frame":    frame["frame"],
                    "time":     frame["time"],
                    "location": frame["location"],
                    "severity": rule["severity"],
                    "message":  rule["message_fn"](frame),
                }
                triggered.append(alert)
        except Exception as e:
            # Don't let one bad rule crash the whole system
            print(f"[ALERT ENGINE] Rule '{rule['name']}' error: {e}")

    return triggered


def evaluate_all_frames(frames: list[dict]) -> list[dict]:
    """
    Runs all rules against every frame in the simulation.

    Parameters:
        frames — list of frames from simulator.run_simulation()

    Returns:
        All alerts from all frames combined.
    """
    all_alerts = []
    for frame in frames:
        alerts = evaluate_frame(frame)
        all_alerts.extend(alerts)
    return all_alerts


def print_alerts(alerts: list[dict]) -> None:
    """Pretty-prints all alerts to the terminal."""
    if not alerts:
        print("\n[ALERTS] No alerts triggered.\n")
        return

    print("\n" + "=" * 60)
    print("  SECURITY ALERTS")
    print("=" * 60)

    # Sort: HIGH first, then MEDIUM, then LOW
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    sorted_alerts = sorted(alerts, key=lambda a: order.get(a["severity"], 9))

    for alert in sorted_alerts:
        icon = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🔵"}.get(alert["severity"], "⚪")
        print(f"\n{icon} [{alert['severity']}] Frame {alert['frame']} — {alert['time']}")
        print(f"   Location : {alert['location']}")
        print(f"   Message  : {alert['message']}")

    print("\n" + "=" * 60)
    highs   = sum(1 for a in alerts if a["severity"] == "HIGH")
    mediums = sum(1 for a in alerts if a["severity"] == "MEDIUM")
    lows    = sum(1 for a in alerts if a["severity"] == "LOW")
    print(f"  Total: {len(alerts)} alert(s) — "
          f"🔴 {highs} HIGH  🟡 {mediums} MEDIUM  🔵 {lows} LOW")
    print("=" * 60 + "\n")


# ─────────────────────────────────────────────
#  Quick self-test
# ─────────────────────────────────────────────
if __name__ == "__main__":
    from simulator import run_simulation

    print("[ALERT ENGINE] Running test with simulated frames...")
    frames = run_simulation(num_frames=15, start_hour=23, start_minute=55)
    alerts = evaluate_all_frames(frames)
    print_alerts(alerts)