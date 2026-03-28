"""
search.py — Drone Security Analyst Agent
=========================================
Provides a simple search interface over stored frames and alerts.
Think of it like a mini search engine for your security footage.

You can search by:
  - Object type  : "truck", "person", "bicycle"
  - Location     : "gate", "garage", "fence"
  - Time         : "00:01", "23:55"
  - Severity     : "high", "medium", "low"
  - Night only   : "night"
"""

from database import search_frames, get_frames_by_time, get_all_alerts, get_all_events


def search_by_object(keyword: str) -> list[dict]:
    """
    Find all frames where a specific object was detected.
    Example: search_by_object("truck")
    """
    return search_frames(keyword)


def search_by_location(location: str) -> list[dict]:
    """
    Find all frames at a specific location.
    Example: search_by_location("main gate")
    """
    return search_frames(location)


def search_by_time(time_str: str) -> list[dict]:
    """
    Find all frames captured at a specific time.
    Example: search_by_time("00:01")
    """
    return get_frames_by_time(time_str)


def search_alerts_by_severity(severity: str) -> list[dict]:
    """
    Get all alerts of a given severity level.
    Example: search_alerts_by_severity("HIGH")
    """
    all_alerts = get_all_alerts()
    return [a for a in all_alerts if a["severity"].upper() == severity.upper()]


def search_night_events() -> list[dict]:
    """Returns all events that occurred during night hours."""
    events = get_all_events()
    return [e for e in events if e.get("is_night")]


def print_results(results: list[dict], title: str = "Search Results") -> None:
    """Pretty-prints search results."""
    print(f"\n{'=' * 60}")
    print(f"  {title.upper()}")
    print(f"{'=' * 60}")

    if not results:
        print("  No results found.")
    else:
        for r in results:
            # Handle both frame and alert dicts
            if "message" in r:
                icon = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🔵"}.get(r["severity"], "⚪")
                print(f"\n  {icon} [{r['severity']}] Frame {r.get('frame','?')} — {r['time']}")
                print(f"     {r['message']}")
            else:
                night = " 🌙" if r.get("is_night") else ""
                print(f"\n  Frame {r.get('frame','?'):>2}{night} [{r['time']}] @ {r['location']}")
                print(f"     {r['description']}")

    print(f"\n  {len(results)} result(s) found")
    print(f"{'=' * 60}\n")


def interactive_search() -> None:
    """
    Simple interactive command-line search tool.
    Type queries to search the indexed frames and alerts.
    """
    print("\n" + "=" * 60)
    print("  DRONE SECURITY — INTERACTIVE SEARCH")
    print("  Commands: object:<keyword>  location:<name>")
    print("            time:<HH:MM>      alerts:<HIGH|MEDIUM|LOW>")
    print("            night             quit")
    print("=" * 60)

    while True:
        try:
            query = input("\n  Search > ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n  Exiting search.")
            break

        if not query or query == "quit":
            print("  Goodbye!")
            break

        if query == "night":
            results = search_night_events()
            print_results(results, "Night-time events")

        elif query.startswith("object:"):
            kw = query.split(":", 1)[1].strip()
            results = search_by_object(kw)
            print_results(results, f"Frames with '{kw}'")

        elif query.startswith("location:"):
            loc = query.split(":", 1)[1].strip()
            results = search_by_location(loc)
            print_results(results, f"Frames at '{loc}'")

        elif query.startswith("time:"):
            t = query.split(":", 1)[1].strip()
            results = search_by_time(t)
            print_results(results, f"Frames at time {t}")

        elif query.startswith("alerts:"):
            sev = query.split(":", 1)[1].strip().upper()
            results = search_alerts_by_severity(sev)
            print_results(results, f"{sev} alerts")

        else:
            # Generic keyword search across everything
            results = search_by_object(query)
            print_results(results, f"Results for '{query}'")


if __name__ == "__main__":
    interactive_search()