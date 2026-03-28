"""
agent.py — Drone Security Analyst Agent
========================================
This is the AI brain of the system.
It takes each frame description and uses an LLM (Claude or GPT)
to produce a structured, intelligent analysis.

It also supports follow-up questions like:
  "What vehicles were seen today?"
  "How many alerts were triggered at the main gate?"

Uses the Anthropic Claude API directly (no LangChain dependency issues).
Falls back to a smart local analyser if no API key is set.
"""

import os
import json
import re
from database import get_all_events, get_all_alerts, search_frames


# ─────────────────────────────────────────────
#  SYSTEM PROMPT — tells the AI its role
# ─────────────────────────────────────────────

SYSTEM_PROMPT = """You are a Drone Security Analyst AI for a property monitoring system.

You receive descriptions of what a drone camera sees, along with telemetry data
(location, time, altitude). Your job is to:

1. Identify what is happening in the scene
2. Assess whether it is suspicious or normal
3. Provide a concise security log entry
4. Flag anything that needs immediate human attention

Always respond in this exact JSON format:
{
  "object_detected": "what was seen (e.g. Blue Ford F150)",
  "activity_summary": "what it was doing",
  "risk_level": "NONE | LOW | MEDIUM | HIGH",
  "log_entry": "one sentence suitable for a security log",
  "recommendation": "what security staff should do (or 'No action needed')"
}

Be concise. Be accurate. Be professional."""


def _call_claude_api(frame: dict) -> dict | None:
    """
    Calls the Anthropic Claude API to analyse a frame.
    Returns parsed JSON dict or None if API call fails.
    """
    try:
        import anthropic
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            return None

        client = anthropic.Anthropic(api_key=api_key)

        user_message = f"""Analyse this drone security frame:

Time: {frame['time']}
Location: {frame['location']}
Is night-time: {frame['is_night']}
Altitude: {frame.get('altitude', 'N/A')} m
Drone speed: {frame.get('speed', 'N/A')} m/s
Camera description: {frame['description']}

Provide your security analysis in the required JSON format."""

        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=400,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )

        text = response.content[0].text.strip()
        # Extract JSON even if there's surrounding text
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            return json.loads(match.group())

    except Exception as e:
        print(f"[AGENT] Claude API error: {e}")

    return None


def _local_analyser(frame: dict) -> dict:
    """
    Smart local fallback analyser — no API key needed.
    Uses keyword matching to produce a structured analysis.
    """
    obj      = frame.get("object", "Unknown object")
    activity = frame.get("activity", "unknown activity")
    location = frame.get("location", "unknown location")
    is_night = frame.get("is_night", False)
    time_str = frame.get("time", "??:??")

    # Determine risk level
    high_keywords   = ["loitering", "dark hoodie", "slowly along the fence"]
    medium_keywords = ["standing still", "approaching", "parked and unattended"]

    risk = "NONE"
    if is_night and any(kw in activity or kw in obj.lower() for kw in high_keywords):
        risk = "HIGH"
    elif any(kw in activity for kw in medium_keywords):
        risk = "MEDIUM"
    elif is_night:
        risk = "LOW"

    # Build recommendation
    if risk == "HIGH":
        rec = f"Dispatch security to {location} immediately."
    elif risk == "MEDIUM":
        rec = f"Monitor {location} closely. Consider sending patrol."
    elif risk == "LOW":
        rec = "Log for review. No immediate action needed."
    else:
        rec = "No action needed."

    return {
        "object_detected":  obj,
        "activity_summary": activity,
        "risk_level":       risk,
        "log_entry":        f"{obj} {activity} at {location} [{time_str}].",
        "recommendation":   rec,
    }


def analyse_frame(frame: dict) -> dict:
    """
    Analyses a single frame using Claude API if available,
    otherwise falls back to the local analyser.

    Parameters:
        frame — one combined telemetry + video frame dict

    Returns:
        Analysis dict with: object_detected, activity_summary,
        risk_level, log_entry, recommendation
    """
    # Try Claude API first
    result = _call_claude_api(frame)
    if result:
        result["_source"] = "claude-api"
        return result

    # Fall back to local keyword analyser
    result = _local_analyser(frame)
    result["_source"] = "local-analyser"
    return result


def analyse_all_frames(frames: list[dict]) -> list[dict]:
    """
    Analyses every frame and returns combined results.

    Parameters:
        frames — list from simulator.run_simulation()

    Returns:
        List of (frame, analysis) dicts merged together.
    """
    results = []
    for frame in frames:
        analysis = analyse_frame(frame)
        combined = {**frame, "analysis": analysis}
        results.append(combined)
        print(f"  [AGENT] Frame {frame['frame']:02d} analysed — "
              f"Risk: {analysis['risk_level']} via {analysis['_source']}")
    return results


def answer_question(question: str) -> str:
    """
    Answers a natural language follow-up question about stored data.
    This is the Q&A / bonus feature.

    Supported questions (examples):
      - "What vehicles were seen?"
      - "Show all truck events"
      - "How many high alerts were there?"
      - "What happened at the main gate?"

    Parameters:
        question — plain English question string

    Returns:
        A plain English answer string.
    """
    q = question.lower()

    # ── Search by object keyword ──
    for keyword in ["truck", "van", "sedan", "suv", "person",
                    "bicycle", "dog", "guard", "hoodie"]:
        if keyword in q:
            results = search_frames(keyword)
            if not results:
                return f"No events found matching '{keyword}'."
            lines = [f"  • {r['description']}" for r in results]
            return (
                f"Found {len(results)} event(s) matching '{keyword}':\n"
                + "\n".join(lines)
            )

    # ── Query alerts ──
    if "alert" in q or "high" in q or "suspicious" in q:
        alerts = get_all_alerts()
        if not alerts:
            return "No alerts have been logged yet."
        highs = [a for a in alerts if a["severity"] == "HIGH"]
        if "high" in q and highs:
            lines = [f"  🔴 [{a['time']}] {a['message']}" for a in highs]
            return f"{len(highs)} HIGH alert(s):\n" + "\n".join(lines)
        lines = [f"  [{a['severity']}] {a['time']} — {a['message']}" for a in alerts[:10]]
        return f"{len(alerts)} total alert(s):\n" + "\n".join(lines)

    # ── Query by location ──
    for loc in ["gate", "garage", "fence", "parking", "entrance", "rooftop"]:
        if loc in q:
            results = search_frames(loc)
            if not results:
                return f"No events found at '{loc}'."
            lines = [f"  • {r['description']}" for r in results]
            return (
                f"Found {len(results)} event(s) at locations matching '{loc}':\n"
                + "\n".join(lines)
            )

    # ── Count events ──
    if "how many" in q or "count" in q or "total" in q:
        events = get_all_events()
        alerts = get_all_alerts()
        return (
            f"Summary:\n"
            f"  • Total frames processed : {len(events)}\n"
            f"  • Total alerts triggered : {len(alerts)}\n"
            f"  • High severity alerts   : {sum(1 for a in alerts if a['severity'] == 'HIGH')}\n"
            f"  • Medium severity alerts : {sum(1 for a in alerts if a['severity'] == 'MEDIUM')}"
        )

    # ── Night events ──
    if "night" in q or "midnight" in q or "dark" in q:
        events = get_all_events()
        night_events = [e for e in events if e.get("is_night")]
        if not night_events:
            return "No night-time events found."
        lines = [f"  • {e['description']}" for e in night_events]
        return f"{len(night_events)} night-time event(s):\n" + "\n".join(lines)

    # ── Fallback ──
    return (
        "I can answer questions like:\n"
        "  • 'Show all truck events'\n"
        "  • 'What happened at the main gate?'\n"
        "  • 'How many alerts were there?'\n"
        "  • 'What happened at night?'"
    )


def print_analysis_results(results: list[dict]) -> None:
    """Pretty-prints all frame analysis results."""
    print("\n" + "=" * 60)
    print("  AI AGENT — FRAME ANALYSIS RESULTS")
    print("=" * 60)

    for r in results:
        a = r["analysis"]
        risk_icon = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🔵", "NONE": "🟢"}.get(
            a["risk_level"], "⚪"
        )
        print(f"\n[Frame {r['frame']:02d}] {risk_icon} {a['risk_level']}")
        print(f"  Detected    : {a['object_detected']}")
        print(f"  Activity    : {a['activity_summary']}")
        print(f"  Log entry   : {a['log_entry']}")
        print(f"  Recommend   : {a['recommendation']}")

    print("\n" + "=" * 60 + "\n")


if __name__ == "__main__":
    from simulator import run_simulation

    print("[AGENT] Analysing simulated frames...")
    frames  = run_simulation(num_frames=8, start_hour=23, start_minute=55)
    results = analyse_all_frames(frames)
    print_analysis_results(results) 