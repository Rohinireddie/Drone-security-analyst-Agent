# Drone Security Analyst (simulated prototype)

An offline prototype that turns deterministic, text-described drone frames into indexed detections and explainable security alerts. It demonstrates the data path from telemetry and video-frame descriptions through analysis, SQLite indexing, alert rules, and a local analyst query interface.

> **Safety and scope:** This repository contains simulated data only. It does not connect to a drone, ingest real video, identify individuals, or provide a live security service. Alerts are illustrative and require human review. Do not treat them as evidence or use them as the sole basis for security decisions.

## Features

- Seeded drone telemetry and frame-description generator, with JSON and CSV samples.
- Transparent text-pattern analyzer for people, vehicles, colors, model names, and activities.
- SQLite persistence with timestamp, object type, subtype, label, and alert indexes.
- Search by caption text, object, location, and timestamp, plus CSV frame export.
- Deterministic loitering, repeat-truck, and consolidated after-hours restricted-zone alerts.
- Alert triage workflow with persisted open, acknowledged, and resolved states.
- Local analyst queries and bounded conversation context; no LLM key or network request is required.
- Optional LangChain tools and a Runnable wrapper for the same local-only analyst.
- Optional local BLIP image captioning adapter and timestamped image-frame manifest interface; no model is downloaded automatically.
- Responsive Streamlit operations console with overview, frame-by-frame replay, frame explorer,
  event search, alert centre, local analyst, and system configuration pages.

## Quick start

Python 3.10+ is recommended.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts\demo.py
python -m pytest -q
streamlit run app.py
```

The demo writes `data/sample_frames.json`, `data/sample_telemetry.csv`, and `data/security.db`. These generated files are intentionally ignored by Git. The Streamlit UI initializes the same simulated records in its local database. Open `http://localhost:8501` after starting Streamlit.

### Optional LangChain integration

```powershell
python -m pip install -r requirements-agent.txt
```

`agent/tools.py` exposes frame-search and alert-listing tools, while `agent/langchain_integration.py` wraps the local analyst as a LangChain Runnable. These integrations do not configure a hosted model or make network requests. Connect a model only after reviewing its privacy and data-handling behavior.

### Optional local image captioning

The assignment's default path uses simulated captions, so no image model is needed. To use the optional local BLIP adapter, install `requirements-vision.txt` and provide an already-downloaded, trusted model directory:

```python
from vision.adapters import LocalBlipCaptioner
from vision.video import analyze_video_frames, load_manifest

captioner = LocalBlipCaptioner(r"C:\models\blip-image-captioning")
frames = load_manifest("docs/frame-manifest.example.json")
for frame, caption, detections in analyze_video_frames(frames, captioner):
    print(frame.timestamp, caption, detections)
```

The adapter loads with `local_files_only=True`; it does not fetch models. Replace the example manifest's image path with a file you are authorized to process. This extracts captions from individual images; it does not decode or connect to a live video stream.

## Example

```text
SIMULATED DATA - not connected to a live drone: processed 12 frames
Alerts:
- [HIGH] Person loitering near main gate across 3 observations.
- [MEDIUM] Truck observed 2 times at multiple locations.
- [HIGH] Vehicle detected in restricted zone main gate after hours.
```

Query the local index from Python:

```python
from database.db import Database
from indexing.index import FrameIndex
from agent.analyst import LocalAnalyst

with Database("data/security.db") as db:
    print(LocalAnalyst(FrameIndex(db)).answer("show truck events"))
```

## Project layout

| Path | Responsibility |
|---|---|
| `telemetry/` | Validated records and seeded simulator |
| `vision/` | Text analyzer, optional caption adapters, and frame-manifest processing |
| `database/` | SQLite schema and persistence |
| `alerts/` | Rule evaluation |
| `indexing/` | Search, end-to-end pipeline, and CSV export |
| `agent/` | Local question routing and bounded context |
| `app.py` | Streamlit UI |
| `scripts/` | Demo and informational load test |
| `tests/` | Automated behavior checks |
| `docs/` | Feature, architecture, test, and AI-tool notes |
| `reports/` | Generated assignment summary PDF |
| `.github/workflows/` | CI test and smoke-test workflow |

## Limits and next steps

The analyzer works on simulated text captions, not pixels; it is not an object-detection model. Data is local and synthetic. A production system would need authenticated ingestion, a real vision model validated for the operating environment, retention/access controls, a monitoring/health design, and human-reviewed alert thresholds. The current rules are demonstrations, not safety guarantees.

See [docs/architecture.md](docs/architecture.md), [docs/testing.md](docs/testing.md), [docs/ai-tools.md](docs/ai-tools.md), and [docs/submission-checklist.md](docs/submission-checklist.md). The PDF report is [reports/Drone_Security_Analyst_Report.pdf](reports/Drone_Security_Analyst_Report.pdf).
