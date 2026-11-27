import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class DashboardSmokeTests(unittest.TestCase):
    def test_dashboard_renders_without_script_errors(self):
        project_root = Path(__file__).resolve().parents[1]
        app = AppTest.from_file(str(project_root / "app.py")).run(timeout=30)
        self.assertEqual(len(app.exception), 0)


if __name__ == "__main__":
    unittest.main()
