"""
main.py — Drone Security Analyst Agent
=======================================
The main entry point. Run this file to start the full system.

It ties together all the modules:
  1. simulator    → generates fake drone + video data
  2. database     → saves everything
  3. agent        → AI analyses each frame
  4. alert_engine → checks for suspicious activity
  5. search       → lets you query the stored data

Usage:
  python main.py              # run with defaults (10 frames, night start)
  python main.py --frames 20  # run with 20 frames
  python main.py --hour 10    # start at 10 AM instead of midnight
  python main.py --search     # run interactive search after simulation
  python main.py --qa         # ask a follow-up question after simulation
"""

import argparse
from datetime import datetime

from simulator    import run_simulation, print_simulation
from database     import init_database, save_event, save_frame, save_alert, reset_database
from agent        import analyse_all_frames, print_analysis_results, answer_question
from alert_engine import evaluate_all_frames, print_alerts
from search       import interactive_search


def print_banner():
    print("\n" + "=" * 60)
    print("  🚁  DRONE SECURITY ANALYST AGENT")
    print("  AI-powered property monitoring prototype")
    print("=" * 60 + "\n")


def print_summary(frames, alerts, analysis_results):
    """Prints a final daily summary."""
    print("\n" + "=" * 60)
    print("  DAILY SUMMARY")
    print("=" * 60)
    print(f"  Frames processed  : {len(frames)}")
    print(f"  Alerts triggered  : {len(alerts)}")
    high   = sum(1 for a in alerts if a["severity"] == "HIGH")
    medium = sum(1 for a in alerts if a["severity"] == "MEDIUM")
    low    = sum(1 for a in alerts if a["severity"] == "LOW")
    print(f"    🔴 HIGH          : {high}")
    print(f"    🟡 MEDIUM        : {medium}")
    print(f"    🔵 LOW           : {low}")

    # Objects seen today
    seen_objects = list({r["object"] for r in frames})
    print(f"\n  Objects detected  : {len(seen_objects)}")
    for obj in seen_objects:
        count = sum(1 for r in frames if r["object"] == obj)
        print(f"    • {obj} ({count}x)")

    print("=" * 60 + "\n")


def run_pipeline(
    num_frames: int = 10,
    start_hour: int = 23,
    start_minute: int = 55,
    reset: bool = False,
    show_simulation: bool = True,
    show_analysis: bool = True,
    run_search: bool = False,
    run_qa: bool = False,
):
    """
    Runs the complete drone security pipeline end-to-end.

    Steps:
      1. Init / reset database
      2. Simulate frames
      3. Save all frames to DB
      4. Analyse frames with AI agent
      5. Run alert engine
      6. Save alerts to DB
      7. Print summary
      8. Optional: interactive search or Q&A
    """
    print_banner()

    # ── Step 1: Database ──────────────────────────────────
    print("[1/6] Initialising database...")
    if reset:
        reset_database()
    else:
        init_database()

    # ── Step 2: Simulation ────────────────────────────────
    print(f"[2/6] Simulating {num_frames} frames starting at {start_hour:02d}:{start_minute:02d}...")
    frames = run_simulation(
        num_frames=num_frames,
        start_hour=start_hour,
        start_minute=start_minute,
    )
    if show_simulation:
        print_simulation(frames)

    # ── Step 3: Save frames ───────────────────────────────
    print("[3/6] Saving frames to database...")
    for frame in frames:
        save_event(frame)
        save_frame(frame)
    print(f"       {len(frames)} frames saved.")

    # ── Step 4: AI analysis ───────────────────────────────
    print("[4/6] Running AI agent analysis...")
    analysis_results = analyse_all_frames(frames)
    if show_analysis:
        print_analysis_results(analysis_results)

    # ── Step 5: Alert engine ──────────────────────────────
    print("[5/6] Running alert engine...")
    alerts = evaluate_all_frames(frames)
    print_alerts(alerts)

    # ── Step 6: Save alerts ───────────────────────────────
    print("[6/6] Saving alerts to database...")
    for alert in alerts:
        save_alert(alert)
    print(f"       {len(alerts)} alert(s) saved.\n")

    # ── Summary ───────────────────────────────────────────
    print_summary(frames, alerts, analysis_results)

    # ── Optional: interactive search ──────────────────────
    if run_search:
        interactive_search()

    # ── Optional: Q&A demo ────────────────────────────────
    if run_qa:
        print("\n" + "=" * 60)
        print("  Q&A — ASK THE AGENT A QUESTION")
        print("  (type 'quit' to exit)")
        print("=" * 60)
        while True:
            try:
                question = input("\n  Your question > ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not question or question.lower() == "quit":
                break
            answer = answer_question(question)
            print(f"\n  Answer:\n  {answer}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Drone Security Analyst Agent")
    parser.add_argument("--frames",  type=int, default=10,   help="Number of frames to simulate")
    parser.add_argument("--hour",    type=int, default=23,   help="Start hour (0-23)")
    parser.add_argument("--minute",  type=int, default=55,   help="Start minute (0-59)")
    parser.add_argument("--reset",   action="store_true",    help="Reset database before running")
    parser.add_argument("--search",  action="store_true",    help="Launch interactive search after run")
    parser.add_argument("--qa",      action="store_true",    help="Launch Q&A mode after run")
    parser.add_argument("--quiet",   action="store_true",    help="Hide detailed frame output")

    args = parser.parse_args()

    run_pipeline(
        num_frames      = args.frames,
        start_hour      = args.hour,
        start_minute    = args.minute,
        reset           = args.reset,
        show_simulation = not args.quiet,
        show_analysis   = not args.quiet,
        run_search      = args.search,
        run_qa          = args.qa,
    )