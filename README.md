# 🚁 Drone Security Analyst Agent

> AI-powered drone security monitoring prototype — FlytBase AI Engineer Assignment

---

## What This Does

A docked drone monitors a fixed property 24/7. This agent processes the drone's **telemetry data** (position, altitude, battery) and **camera feed** (simulated as text descriptions) in real time using AI.

It automatically:
- 🔍 **Detects** objects and activities — people, vehicles, suspicious behaviour
- 📋 **Logs** every event with timestamp and location
- 🚨 **Alerts** security staff instantly when something looks wrong
- 🔎 **Indexes** every frame so you can search historical footage
- 🖥️ **Displays** everything on a live security dashboard

**Sample output:**
```
Log   : Blue Ford F150 spotted at garage [12:00] — parked and unattended.
Alert : HIGH — Person loitering at main gate during night hours [00:01].
Search: search_by_object("truck") returns 2 frames found
```

---

## Project Structure

```
drone-security-agent/
├── main.py            ← Run this — ties everything together
├── simulator.py       ← Generates fake telemetry + video frame descriptions
├── database.py        ← SQLite storage (events, frames, alerts — 3 tables)
├── agent.py           ← AI brain: Claude API + smart local fallback
├── alert_engine.py    ← 7 rule-based alert checks (HIGH / MEDIUM / LOW)
├── search.py          ← Keyword, location, and time search over stored frames
├── tests.py           ← 36 automated tests — all passing
├── dashboard.html     ← Live security dashboard (open in any browser)
└── README.md          ← This file
```

---

## Setup

### 1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/drone-security-agent
cd drone-security-agent
```

### 2. Install the only dependency
```bash
pip install anthropic
```
sqlite3 is built into Python — nothing else needed.

### 3. (Optional) Add your API key for live AI analysis
```bash
# Mac / Linux
export ANTHROPIC_API_KEY="your-key-here"

# Windows
set ANTHROPIC_API_KEY=your-key-here
```
Without a key the system uses a smart local fallback — everything still works.

---

## How to Run

### Full pipeline (default: 10 frames starting at 23:55)
```bash
python main.py
```

### Custom options
```bash
python main.py --frames 20          # simulate 20 frames
python main.py --hour 0 --minute 1  # start at 00:01
python main.py --reset              # wipe database and start fresh
python main.py --search             # interactive search after run
python main.py --qa                 # Q&A mode after run
python main.py --quiet              # hide detailed frame output
```

### Open the live dashboard
Just double-click dashboard.html in your file explorer — it opens in any browser with no server needed.

### Run the test suite
```bash
python tests.py
```

### Run individual modules
```bash
python simulator.py      # see sample frame data
python alert_engine.py   # test alert rules
python agent.py          # test AI analysis
python search.py         # interactive search (run main.py first)
```

---

## System Architecture

```
INPUT LAYER
  simulator.py — telemetry + video frame descriptions
        |
AI PROCESSING
  agent.py — Claude API (fallback: local keyword analyser)
        |
  ______|______
  |            |
alert_engine  database.py
7 alert rules  events, frames, alerts tables (SQLite)
  |            |
OUTPUT LAYER
  dashboard.html — live UI    search.py — query interface
```

---

## Alert Rules

| Severity | Rule | Condition |
|----------|------|-----------|
| HIGH | Night loitering | Loitering detected after 22:00 |
| HIGH | Night intruder | Dark hoodie spotted at night |
| HIGH | Gate approach at night | Approaching main gate after 22:00 |
| MEDIUM | Slow fence movement | Moving slowly along perimeter fence |
| MEDIUM | Unattended vehicle | Vehicle parked after hours |
| MEDIUM | Stationary person | Standing still for several minutes |
| LOW | Low battery | Drone battery drops below 20% |

---

## Search Examples

```python
from search import search_by_object, search_by_location, search_by_time

search_by_object("truck")        # all frames with a truck
search_by_location("main gate")  # all events at the main gate
search_by_time("00:01")          # all frames at that time
```

Or use the interactive CLI after running main.py:
```
python main.py --search

Search > object:truck
Search > location:main gate
Search > alerts:HIGH
Search > night
```

---

## Test Results

```
Simulator      11/11 tests passed
Database        8/8  tests passed
Alert Engine    5/5  tests passed
AI Agent        8/8  tests passed
Search          4/4  tests passed
TOTAL          36/36 tests passed
```

---

## AI Tools Used

| Tool | How it was used |
|------|----------------|
| Claude API | Runtime frame analysis via claude-sonnet-4-5, structured JSON output |
| Claude.ai | Architecture review, boilerplate generation, test case suggestions |
| Impact | Roughly 60-70% time saved on setup, documentation, and test structure |
| What I wrote | Alert rules, DB schema, fallback analyser, dashboard design, prompt engineering |

---

## Design Decisions

**Why SQLite?** Zero setup, single file, perfect for a prototype. Swap for PostgreSQL in production.

**Why text frames instead of real video?** Removes GPU and OpenCV dependency. Keeps focus on the AI agent pipeline, which is what the assignment evaluates.

**Why rule-based alerts AND AI analysis?** Rules are fast, predictable, and auditable. AI adds nuance and context. They complement each other.

**Why Claude over GPT-4?** Better structured JSON output for this prompt style. Local fallback means no hard external dependency.

---

## What I Would Add With More Time

- Real video input using OpenCV and BLIP-2 or LLaVA for actual frame analysis
- Vector search using ChromaDB or FAISS for semantic similarity queries
- FastAPI backend so the dashboard reads real database data
- Multi-drone support for fleet management across zones
- Email and SMS HIGH alerts via Twilio or SendGrid
- Auto-generated daily PDF security summary reports

---

## License

Private repository — for FlytBase evaluation purposes only.
