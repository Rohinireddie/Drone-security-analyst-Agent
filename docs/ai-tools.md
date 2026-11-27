# AI-assisted development notes

This prototype was created with AI-assisted coding support. The assistance was used to translate the assignment into a small architecture, draft the deterministic text analyzer and alert rules, scaffold SQLite indexing and test cases, and prepare the documentation. The default analyzer and rule engine are ordinary local Python code; no generative model is invoked by the default app. Optional local image captioning uses a separately supplied pretrained model. Optional LangChain adapters do not select a model or call a provider.

## Human review and verification

- The frame descriptions and telemetry are visibly marked as simulated.
- Object extraction uses auditable keyword patterns rather than claiming visual understanding.
- Alert rules have explicit thresholds and tests for the expected scenarios.
- Default queries execute locally against SQLite. No API credentials or network calls are needed.
- The test suite checks the expected frame, detection, and alert outputs.

## Known limitations

AI assistance does not validate the suitability of these rules for actual property security. Synthetic examples are too small to establish accuracy, fairness, or operational reliability. A real deployment would require domain review, representative evaluation data, privacy/security review, and operator oversight.
