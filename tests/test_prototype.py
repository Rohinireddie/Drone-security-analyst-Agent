import importlib.util
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from agent.analyst import LocalAnalyst
from agent.context import ConversationContext
from agent.langchain_integration import build_langchain_analyst
from agent.tools import build_langchain_tools, list_alerts, search_frames
from database.db import Database
from indexing.export import export_frames
from indexing.index import FrameIndex
from indexing.pipeline import ProcessingPipeline
from telemetry.models import FrameRecord
from telemetry.loader import load_simulated_csv, load_simulated_json
from telemetry.simulator import build_frames, write_sample_data
from vision.analyzer import analyze_description
from vision.adapters import SimulatedCaptioner
from vision.video import VideoFrame, analyze_video_frames, load_manifest


class PrototypeTests(unittest.TestCase):
    def setUp(self):
        self.database = Database(":memory:")
        self.pipeline = ProcessingPipeline(self.database)
        self.frames = build_frames()
        self.alerts = self.pipeline.process(self.frames)

    def tearDown(self):
        self.database.close()

    def test_seeded_simulation_is_deterministic(self):
        self.assertEqual(build_frames(), build_frames())
        self.assertEqual(len(self.frames), 12)

    def test_frame_validation_rejects_live_source_and_bad_coordinates(self):
        with self.assertRaises(ValueError):
            FrameRecord("x", "2026-01-01T00:00:00", "gate", 100, 0, 1, 0, "test").validate()
        with self.assertRaises(ValueError):
            FrameRecord("x", "2026-01-01T00:00:00", "gate", 0, 0, 1, 0, "test", False).validate()

    def test_analyzer_extracts_vehicle_color_model_and_activity(self):
        detections = analyze_description("Blue Ford F150 entering through the main gate.")
        self.assertEqual(detections[0]["object_type"], "vehicle")
        self.assertEqual(detections[0]["label"], "blue Ford F150")
        self.assertEqual(detections[0]["activity"], "entry")

    def test_analyzer_identifies_person_loitering(self):
        detection = analyze_description("Person pacing near the main gate.")[0]
        self.assertEqual((detection["object_type"], detection["activity"]), ("person", "loitering"))

    def test_analyzer_respects_explicit_negative_mentions(self):
        self.assertEqual(
            analyze_description("Routine patrol frame; no person or vehicle visible."),
            [],
        )

    def test_pipeline_indexes_all_frames_and_detections(self):
        counts = self.database.counts()
        self.assertEqual(counts["frames"], 12)
        self.assertGreater(counts["detections"], 0)

    def test_alerts_include_loitering_repeat_vehicle_and_restricted_zone(self):
        categories = {alert["category"] for alert in self.alerts}
        self.assertIn("Loitering", categories)
        self.assertIn("Repeat vehicle", categories)
        self.assertIn("After-hours restricted zone", categories)
        restricted = [
            alert for alert in self.alerts
            if alert["category"] == "After-hours restricted zone"
        ]
        self.assertEqual(len(restricted), 3)
        main_gate_people = [
            alert for alert in restricted
            if alert["location"] == "main gate" and "Person" in alert["message"]
        ]
        self.assertEqual(len(main_gate_people), 2)

    def test_loitering_alert_uses_the_contiguous_incident_window(self):
        alert = next(alert for alert in self.alerts if alert["category"] == "Loitering")
        self.assertIn("T00:01:00", alert["first_seen"])
        self.assertIn("T00:16:00", alert["last_seen"])

    def test_object_and_location_index_filters(self):
        trucks = FrameIndex(self.database).search(object_name="truck")
        garage = FrameIndex(self.database).search(location="garage")
        self.assertEqual(len(trucks), 2)
        self.assertEqual(len(garage), 2)
        noon = FrameIndex(self.database).search(
            since="2026-11-27T12:00:00", until="2026-11-27T12:00:59"
        )
        self.assertEqual(len(noon), 1)
        self.assertIn("Blue Ford F150", noon[0]["description"])
        self.assertEqual(
            len(FrameIndex(self.database).search(text="Ford F150")),
            2,
        )

    def test_pipeline_reprocessing_is_idempotent(self):
        before = self.database.counts()
        self.pipeline.process(self.frames)
        self.assertEqual(self.database.counts(), before)

    def test_alert_sync_removes_obsolete_rules_but_keeps_current_status(self):
        kept = self.alerts[0]
        stale = self.alerts[1]
        self.database.set_alert_status(kept["alert_key"], "acknowledged")
        self.database.set_alert_status(stale["alert_key"], "resolved")
        self.database.store_alerts([kept])
        remaining = self.database.get_alerts()
        self.assertEqual([alert["alert_key"] for alert in remaining], [kept["alert_key"]])
        self.assertEqual(remaining[0]["status"], "acknowledged")

    def test_alert_workflow_status_persists_and_can_reopen(self):
        alert = self.database.get_alerts()[0]
        self.database.set_alert_status(alert["alert_key"], "acknowledged")
        self.assertEqual(
            self.database.get_alerts(status="acknowledged")[0]["alert_key"],
            alert["alert_key"],
        )
        self.pipeline.process(self.frames)
        persisted = next(
            item for item in self.database.get_alerts()
            if item["alert_key"] == alert["alert_key"]
        )
        self.assertEqual(persisted["status"], "acknowledged")
        self.database.set_alert_status(alert["alert_key"], "resolved")
        self.database.set_alert_status(alert["alert_key"], "open")
        reopened = next(
            item for item in self.database.get_alerts()
            if item["alert_key"] == alert["alert_key"]
        )
        self.assertEqual(reopened["status"], "open")

    def test_shared_database_serializes_cross_thread_access(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _value: self.database.counts()["frames"], range(20)))
        self.assertEqual(results, [len(self.frames)] * 20)

    def test_local_analyst_answers_object_and_alert_queries(self):
        analyst = LocalAnalyst(FrameIndex(self.database))
        self.assertIn("Ford F150", analyst.answer("show truck events"))
        self.assertIn("12:00", analyst.answer("show truck events at 12:00"))
        self.assertIn("Loitering", analyst.answer("show alerts"))
        self.assertIn("person", analyst.answer("who was at the gate").lower())

    def test_context_is_bounded_and_validated(self):
        context = ConversationContext(max_turns=2)
        for value in range(3):
            context.add(str(value), str(value))
        self.assertEqual([turn["question"] for turn in context.recent()], ["1", "2"])
        with self.assertRaises(ValueError):
            ConversationContext(max_turns=0)

    def test_sample_export_files_are_written(self):
        with tempfile.TemporaryDirectory() as temp:
            json_path = Path(temp) / "sample.json"
            csv_path = Path(temp) / "sample.csv"
            write_sample_data(self.frames, json_path, csv_path)
            self.assertTrue(json_path.exists())
            self.assertEqual(len(csv_path.read_text(encoding="utf-8").splitlines()), 13)

    def test_simulation_loaders_validate_generated_files(self):
        with tempfile.TemporaryDirectory() as temp:
            json_path = Path(temp) / "sample.json"
            csv_path = Path(temp) / "sample.csv"
            write_sample_data(self.frames, json_path, csv_path)
            self.assertEqual(load_simulated_json(json_path), self.frames)
            self.assertEqual(load_simulated_csv(csv_path), self.frames)

    def test_simulated_captioner_and_video_frame_iteration(self):
        captioner = SimulatedCaptioner()
        self.assertEqual(captioner.caption_text("  Blue truck at gate  "), "Blue truck at gate")
        frame = VideoFrame("V1", "2026-11-27T12:00:00", "synthetic-frame.jpg")

        class FakeCaptioner:
            def caption(self, image_path):
                return "Blue Ford F150 at garage."

        results = list(analyze_video_frames([frame], FakeCaptioner()))
        self.assertEqual(results[0][0], frame)
        self.assertEqual(results[0][2][0]["subtype"], "truck")

    def test_frame_manifest_is_validated(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = Path(temp) / "frames.json"
            manifest.write_text(
                '[{"frame_id":"V1","timestamp":"2026-11-27T12:00:00",'
                '"image_path":"frame.jpg"}]',
                encoding="utf-8",
            )
            self.assertEqual(load_manifest(manifest)[0].frame_id, "V1")

    def test_csv_index_export_is_queryable(self):
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / "exports" / "frames.csv"
            count = export_frames(self.database, destination, object_name="truck")
            self.assertEqual(count, 2)
            self.assertIn("Blue Ford F150", destination.read_text(encoding="utf-8"))

    def test_empty_analyst_question_is_rejected(self):
        with self.assertRaises(ValueError):
            LocalAnalyst(FrameIndex(self.database)).answer("  ")

    @unittest.skipUnless(
        importlib.util.find_spec("langchain_core") is not None,
        "install requirements-agent.txt to test LangChain integrations",
    )
    def test_agent_tools_query_local_index(self):
        index = FrameIndex(self.database)
        self.assertEqual(len(search_frames(index, object_name="truck")), 2)
        self.assertEqual(len(list_alerts(index, severity="high")), 4)
        tools = build_langchain_tools(index)
        result = tools[0].invoke({"object_name": "truck"})
        self.assertEqual(len(result), 2)
        chain = build_langchain_analyst(index)
        self.assertIn("Ford F150", chain.invoke({"question": "show truck events"}))


if __name__ == "__main__":
    unittest.main()
