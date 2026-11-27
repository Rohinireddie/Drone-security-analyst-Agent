"""Configuration for the simulated property-monitoring prototype."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
DATABASE_PATH = DATA_DIR / "security.db"
SAMPLE_JSON_PATH = DATA_DIR / "sample_frames.json"
SAMPLE_CSV_PATH = DATA_DIR / "sample_telemetry.csv"
SIMULATED_PROPERTY = "Maplewood Demo Property"
SIMULATION_DATE = "2026-11-27"
DATA_LABEL = "SIMULATED DATA - not connected to a live drone"
LOITER_MIN_OBSERVATIONS = 3
LOITER_MINUTES = 10
LOITER_MAX_GAP_MINUTES = 20
REPEAT_VEHICLE_MIN_OBSERVATIONS = 2
RESTRICTED_START_HOUR = 22
RESTRICTED_END_HOUR = 5
ALERT_INCIDENT_GAP_MINUTES = 20

ZONES = {
    "main gate": {"restricted": True},
    "garage": {"restricted": False},
    "east perimeter": {"restricted": True},
    "courtyard": {"restricted": False},
}
