# Assignment submission checklist

- [x] Feature value and three requirements: [architecture.md](architecture.md)
- [x] Architecture and processing data flow: [architecture.md](architecture.md)
- [x] Simulated video-frame descriptions and telemetry: `telemetry/simulator.py`
- [x] Object/event analysis component: `vision/analyzer.py`
- [x] Frame-by-frame SQLite indexing and query: `database/db.py`, `indexing/`
- [x] Predefined alerts with deterministic test cases: `alerts/rules.py`, `tests/`
- [x] Test and load-test scripts: `tests/`, `scripts/load_test.py`
- [x] README and AI-assisted development notes: [README.md](../README.md), [ai-tools.md](ai-tools.md)
- [x] PDF summary: [Drone_Security_Analyst_Report.pdf](../reports/Drone_Security_Analyst_Report.pdf)
- [x] Optional VLM caption adapter: `vision/adapters.py` (local model only; dependencies are optional)
- [x] Optional LangChain query tools and runnable integration: `agent/tools.py`, `agent/langchain_integration.py`
- [x] Optional simulated data loader, UI date/time filtering, and bounded analyst session context
- [x] Continuous integration workflow: `.github/workflows/tests.yml`
- [ ] Create a private GitHub repository, push the project, and invite the assignment reviewer. This must be done through the candidate's authenticated account; no account or repository was available in this workspace.

This submission implements the assignment as a simulated prototype, not a production or live-drone system. The optional VLM requires a separately approved local model checkpoint and has not been used to claim test coverage or detection accuracy.
