# Testing and QA

## Run checks

```powershell
python -m pytest -q
python scripts\demo.py
python scripts\load_test.py
```

`tests/test_prototype.py` checks deterministic generation, input validation, text extraction, SQLite indexing, object/location/text/time filters, loitering/repeat/restricted-zone alert grouping, idempotent reprocessing, persistent alert triage, serialized cross-thread SQLite access, local analyst answers, bounded context, simulated JSON/CSV loading and export, manifest/frame iteration, and optional LangChain tools/Runnable. `tests/test_ui_smoke.py` executes all seven Streamlit pages and checks for script exceptions.

The optional BLIP adapter is intentionally not downloaded or exercised by the default test suite. Its constructor requires a local model directory and uses `local_files_only=True`.

## Demonstration acceptance cases

| Case | Expected result |
|---|---|
| Blue Ford F150 at garage, 12:00 | Vehicle detection includes blue color and `Ford F150` label |
| Repeated simulated truck descriptions | One medium-severity repeat-vehicle alert |
| Three loitering descriptions at main gate from 00:01–00:16 | High-severity loitering alert |
| Person/vehicle in main gate at 23:41 or 23:48 | High-severity after-hours restricted-zone alert |
| Search for `truck` | Returns both truck frames |
| Search between 12:00 and 12:00:59 | Returns the Blue Ford F150 garage frame |
| Reprocess same frame IDs | Frame, detection, and alert counts remain stable |

## Load-test script

`scripts/load_test.py` processes a configurable count of synthetic routine frames in an in-memory SQLite database and prints elapsed time and throughput. It is a smoke/performance probe, not a production benchmark. Results depend on the machine and should not be generalized.
