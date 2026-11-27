# Feature specification and architecture

## Value proposition

Help property operators review simulated patrol events faster by placing frame descriptions and basic drone telemetry in one timestamped, searchable local index, then surfacing a small set of explainable alerts for human review.

## Key requirements

1. Process deterministic simulated frame descriptions and telemetry records; reject records marked as live.
2. Store frames and detections in SQLite and support queries by time, location, and object.
3. Generate transparent alerts for sustained gate loitering, repeated truck sightings, and after-hours detections in configured restricted zones.

## Data flow

```text
Seeded simulator
      |
      v
FrameRecord validation
      |
      v
Text analyzer (simulated descriptions)
      |
      +----> SQLite frames and detections ----> object/location/time search
      |                  |
      v                  v
Rule engine ----------> SQLite alerts -------> Streamlit / local analyst
                         |
                         +--------------------> CSV export
```

## Components and boundaries

- `telemetry.simulator` generates a stable scenario and exports JSON/CSV for inspection.
- `FrameRecord.validate` checks timestamps, coordinate ranges, and simulation-only provenance.
- `vision.analyzer` applies explicit lexical patterns. It is not a vision model, and its output should not be confused with real visual inference.
- `vision.adapters` provides the default simulated caption adapter and an optional local-only BLIP adapter; `vision.video` processes a timestamped image manifest one frame at a time.
- `database.db` owns the SQLite schema, indexes, and basic persistence operations.
- `indexing.pipeline` validates, analyzes, persists, and evaluates the frames; frame IDs make reprocessing safe.
- `alerts.rules` emits alerts with rule category, severity, message, timestamps, location, and frame reference.
- `agent.analyst` performs local keyword routing against the index; optional `agent.tools` and `agent.langchain_integration` expose the same functions as LangChain tools/Runnable without configuring an external model.
- `app.py` offers a small Streamlit UI over the same records.
- `.github/workflows/tests.yml` runs the automated test suite and demo/load smoke checks on pushes and pull requests.

## Alert rules

- **Loitering:** at least three person observations described as standing/pacing/remaining in the main gate zone, in one contiguous cluster with no gap over 20 minutes, spanning at least 10 minutes.
- **Repeat truck:** at least two truck observations on the same simulated date. Matching is based on the normalized text label, not a visual identity match.
- **After-hours restricted zone:** person or vehicle detections in a configured restricted zone at or after 22:00 and before 05:00 are grouped into one incident when observations are within the configured gap.
- Alert triage status (open, acknowledged, resolved) is stored separately so re-running deterministic rules does not reset operator workflow state.

These are deterministic examples. They can produce false positives and are not security recommendations. The dashboard is a local monitoring/replay/search prototype; its telemetry and timeline are synthetic rather than a live stream.

## Storage and privacy

SQLite is local to the project folder. Sample data is synthetic and is not committed by default. There is no face recognition, identity inference, live-video connection, telemetry network client, or cloud storage. Optional image captioning requires a local checkpoint chosen by the operator. LangChain adapters are tools only; they do not configure an LLM provider.
